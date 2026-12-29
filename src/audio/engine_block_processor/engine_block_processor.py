"""The work on one block: microphone through the filter chain to every listener."""

import math
import time
from collections.abc import Callable

import numpy as np

from src.audio.audio_engine_config import AudioEngineConfig
from src.audio.audio_engine_constants import AudioEngineConstants
from src.audio.enums import MonitorOutputTarget
from src.audio.i_monitor_block_sink import IMonitorBlockSink
from src.audio.i_output_block_sink import IOutputBlockSink
from src.audio.i_reference_block_source import IReferenceBlockSource
from src.audio.i_take_block_sink import ITakeBlockSink
from src.audio.microphone_link import MicrophoneLink
from src.diagnostics import RuntimeEventCategory, RuntimeLog
from src.dsp_graph import AudioPipelineService, PipelineBlockOutput
from src.dsp_math import RingBufferMetrics, ScratchBuffer, StreamingResampler
from src.visualizer import TelemetryCollectorService


class EngineBlockProcessor:
    """Owns the block buffers and the resampler, and what is done with every block.

    Only the DSP worker calls m_has_block and m_process_block. m_prepare runs without a worker.
    """

    def __init__(
        self,
        read_config: Callable[[], AudioEngineConfig],
        microphone: MicrophoneLink,
        pipeline: AudioPipelineService,
        telemetry: TelemetryCollectorService,
        reference: IReferenceBlockSource,
        monitor: IMonitorBlockSink,
        outputs: IOutputBlockSink,
        recorder: ITakeBlockSink | None,
    ) -> None:
        """Bind source, filter chain and listeners; read_config gives the config of now."""
        try:
            self.__m_read_config: Callable[[], AudioEngineConfig] = read_config
            self.__m_microphone: MicrophoneLink = microphone
            self.__m_pipeline: AudioPipelineService = pipeline
            self.__m_telemetry: TelemetryCollectorService = telemetry
            self.__m_reference: IReferenceBlockSource = reference
            self.__m_monitor: IMonitorBlockSink = monitor
            self.__m_outputs: IOutputBlockSink = outputs
            self.__m_recorder: ITakeBlockSink | None = recorder
            config = read_config()
            block_size = config.m_get_buffer_size_samples()
            self.__m_resampler: StreamingResampler = StreamingResampler(
                src_rate=config.m_input_sample_rate, dst_rate=config.m_sample_rate
            )
            self.__m_scratch_in: np.ndarray = np.zeros(block_size, dtype=np.float32)
            self.__m_scratch_ref: np.ndarray = np.zeros(
                self.__m_resampler.m_get_output_limit(block_size), dtype=np.float32
            )
        except Exception as exc:
            raise RuntimeError(f"Failed initializing EngineBlockProcessor: {exc}") from exc
        finally:
            pass

    def m_prepare(self, config: AudioEngineConfig) -> bool:
        """Prepare all that depends on the rates and the block size; raises if impossible.

        A filter that refuses the rate is logged and stops nothing: a dead microphone would be
        worse than one bad filter.
        """
        sample_rate = config.m_sample_rate
        try:
            block_size = config.m_get_buffer_size_samples()
            converted = self.__m_resampler.m_configure(config.m_input_sample_rate, sample_rate)
            if converted.m_is_err():
                raise RuntimeError(converted.m_get_message())
            self.__m_microphone.m_prepare(block_size, config.m_input_sample_rate)
            self.__m_monitor.m_set_sample_rate(sample_rate)
            self.__m_scratch_in = np.zeros(block_size, dtype=np.float32)
            self.__m_scratch_ref = np.zeros(
                self.__m_resampler.m_get_output_limit(block_size), dtype=np.float32
            )
            captured = self.__m_reference.m_update_sample_rate(
                sample_rate=sample_rate, block_size=block_size
            )
            if captured.m_is_err():  # echo cancelling rests; the capture is retried on its own
                RuntimeLog.s_Warning(captured.m_get_message(), RuntimeEventCategory.DEVICE)
            filtered = self.__m_pipeline.m_update_sample_rate(sample_rate)
            if filtered.m_is_err():
                RuntimeLog.s_Error(filtered.m_get_message(), RuntimeEventCategory.DSP)
            self.__m_telemetry.m_update_stream_timing(
                sample_rate=sample_rate, buffer_size=block_size
            )
            if self.__m_recorder is not None:
                # A block of a slow microphone grows on its way to the engine rate.
                block_frames = math.ceil(block_size * sample_rate / config.m_input_sample_rate)
                self.__m_recorder.m_set_stream_format(sample_rate, block_frames)
            return True
        except Exception as exc:
            raise RuntimeError(
                AudioEngineConstants.MSG_NOT_PREPARED.format(
                    input_rate=config.m_input_sample_rate, rate=sample_rate, reason=exc
                )
            ) from exc
        finally:
            pass

    def m_has_block(self) -> bool:
        """Return True when the microphone delivered a whole block."""
        try:
            return self.__m_microphone.m_get_available() >= self.__m_scratch_in.shape[0]
        except Exception as exc:
            raise RuntimeError(f"Microphone buffer unavailable: {exc}") from exc
        finally:
            pass

    def m_process_block(self) -> bool:
        """Pull mic+loopback audio, run DSP DAG, route monitor/recorder, and emit telemetry."""
        try:
            config = self.__m_read_config()
            self.__m_microphone.m_read_into(self.__m_scratch_in)
            # As the scratch array: valid for this block only.
            raw_norm = self.__m_resampler.m_process_shared(self.__m_scratch_in)
            ref_len = int(raw_norm.shape[0])
            self.__m_scratch_ref = ScratchBuffer.s_Ensure(self.__m_scratch_ref, ref_len)
            ref_view = self.__m_scratch_ref[:ref_len]
            ref_state = self.__m_reference.m_read_aligned_block(ref_view, ref_len)

            t_start = time.perf_counter_ns()
            block_out = self.__m_pipeline.m_process_block(
                raw_norm, far_end_reference=ref_view, ref_has_signal=ref_state.m_has_signal()
            )
            total_ns = time.perf_counter_ns() - t_start
            monitor_buf = block_out.m_monitor_buffer
            self.__m_route(config, raw_norm, block_out)
            self.__m_telemetry.m_collect_cycle(
                input_buffer=raw_norm,
                output_buffer=monitor_buf,
                total_dsp_ns=total_ns,
                executed_nodes=block_out.m_executed_nodes,
                read_ring_metrics=self.m_get_ring_metrics,
                audition_label=block_out.m_audition_label,
                audition_nodes=block_out.m_audition_nodes,
            )
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_route(
        self, config: AudioEngineConfig, raw: np.ndarray, block_out: PipelineBlockOutput
    ) -> bool:
        """Hand the block to the recorder, the browser page and the hardware outputs."""
        try:
            monitor_buf = block_out.m_monitor_buffer
            target = config.m_monitor_target
            # D6 (Task 21-002A): recording, browser monitor and hardware outputs run concurrently.
            if self.__m_recorder is not None and self.__m_recorder.m_is_recording():
                self.__m_recorder.m_push_aligned_pair(
                    raw, monitor_buf, block_out.m_get_monitor_delay_samples()
                )
            if config.m_monitor_enabled and target == MonitorOutputTarget.BROWSER_PAGE:
                self.__m_monitor.m_push_monitor_block(monitor_buf)
            is_on_hardware = (
                config.m_monitor_enabled and target == MonitorOutputTarget.HARDWARE_DEVICE
            )
            return self.__m_outputs.m_push(
                block_out.m_master_buffer, monitor_buf if is_on_hardware else None
            )
        except Exception:
            raise
        finally:
            pass

    def m_get_ring_metrics(self) -> dict[str, RingBufferMetrics]:
        """Return the counters of both rings, and what Windows lost before the input ring."""
        try:
            return {
                AudioEngineConstants.KEY_MICROPHONE: self.__m_microphone.m_get_loss_metrics(),
                AudioEngineConstants.KEY_INPUT_RING: self.__m_microphone.m_get_ring_metrics(),
                AudioEngineConstants.KEY_BROWSER_RING: self.__m_monitor.m_get_ring_metrics(),
            }
        except Exception:
            return {}
        finally:
            pass
