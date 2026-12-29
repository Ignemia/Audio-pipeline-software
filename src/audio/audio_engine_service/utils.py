"""Per-block audio processing, diagnostics, and lifecycle helpers for AudioEngineService."""

import contextlib
import functools
import math
import threading
import time
from collections.abc import Callable
from typing import ParamSpec, TypeVar

import numpy as np

from src.audio.audio_engine_config import AudioEngineConfig
from src.audio.audio_engine_constants import AudioEngineConstants
from src.audio.browser_audio_stream_service import BrowserAudioStreamService
from src.audio.dual_track_recorder_service import DualTrackRecorderService
from src.audio.enums import MonitorOutputTarget
from src.audio.hardware_output_bus import HardwareOutputBus
from src.audio.i_managed_audio_stream import IManagedAudioStream
from src.audio.loopback_reference_service import LoopbackReferenceService
from src.audio.worker_command_executor import WorkerCommandExecutor
from src.diagnostics import RuntimeEventCategory, RuntimeLog
from src.dsp_core import ServiceResult
from src.dsp_graph import AudioPipelineService, PipelineFaultSummary
from src.dsp_math import (
    RingBufferConstants,
    RingBufferMetrics,
    SpscRingBuffer,
    StreamingResampler,
)
from src.visualizer import TelemetryCollectorService
from src.win32 import AudioThreadPriority

Params = ParamSpec("Params")
Data = TypeVar("Data")


def Audio_Process_Engine_Block(
    cfg: AudioEngineConfig,
    in_ring: SpscRingBuffer,
    scratch_in: np.ndarray,
    scratch_ref: np.ndarray,
    resampler: StreamingResampler,
    loopback: LoopbackReferenceService,
    pipeline: AudioPipelineService,
    recorder: DualTrackRecorderService | None,
    browser_stream: BrowserAudioStreamService,
    output_bus: HardwareOutputBus,
    telemetry: TelemetryCollectorService,
    read_ring_metrics: Callable[[], dict[str, RingBufferMetrics]],
) -> np.ndarray:
    """Pull mic+loopback audio, run DSP DAG, route monitor/recorder, and emit telemetry."""
    try:
        in_ring.m_read_into(scratch_in)
        raw_norm = resampler.m_process_shared(scratch_in)  # as scratch_in: this block only
        ref_len = int(raw_norm.shape[0])
        next_ref = (
            scratch_ref
            if scratch_ref.shape[0] >= ref_len
            else np.zeros(ref_len, dtype=np.float32)
        )
        ref_view = next_ref[:ref_len]
        ref_state = loopback.m_read_aligned_block(ref_view, ref_len)

        t_start = time.perf_counter_ns()
        block_out = pipeline.m_process_block(
            raw_norm, far_end_reference=ref_view, ref_has_signal=ref_state.m_has_signal()
        )
        total_ns = time.perf_counter_ns() - t_start
        monitor_buf = block_out.m_get_monitor_buffer()

        monitor_on = cfg.m_is_monitor_enabled()
        target = cfg.m_get_monitor_target()
        # D6 (Task 21-002A): recording, browser monitor and hardware outputs run concurrently.
        if recorder is not None and recorder.m_is_recording():
            recorder.m_push_aligned_pair(raw_norm, monitor_buf)
        if monitor_on and target == MonitorOutputTarget.BROWSER_PAGE:
            browser_stream.m_push_monitor_block(monitor_buf)
        hw_monitor = (
            monitor_buf if monitor_on and target == MonitorOutputTarget.HARDWARE_DEVICE else None
        )
        output_bus.m_push(block_out.m_get_master_buffer(), hw_monitor)

        telemetry.m_collect_cycle(
            input_buffer=raw_norm,
            output_buffer=monitor_buf,
            total_dsp_ns=total_ns,
            executed_nodes=block_out.m_get_executed_nodes(),
            read_ring_metrics=read_ring_metrics,
            audition_label=block_out.m_get_audition_label(),
            audition_nodes=block_out.m_get_audition_nodes(),
        )
        return next_ref
    except Exception as exc:
        raise exc
    finally:
        pass


def Audio_Run_At_Audio_Priority(run_loop: Callable[[], int]) -> int:
    """Run a worker loop in Windows' "Pro Audio" class, so that a game cannot starve it.

    The thread works on at normal priority when Windows refuses, and on other systems.
    """
    priority = AudioThreadPriority()
    try:
        priority.m_raise()
        return run_loop()
    except Exception:
        return 0
    finally:
        priority.m_restore()


def Audio_Build_Dsp_Health_Dict(
    summary: PipelineFaultSummary,
    consecutive_errors: int,
) -> dict[str, object]:
    """Build GET /api/state dsp_health payload dictionary."""
    try:
        degraded = (
            consecutive_errors > 0
            or len(summary.m_get_bypassed_ids()) > 0
            or len(summary.m_get_failing_ids()) > 0
        )
        return {
            AudioEngineConstants.KEY_DEGRADED: degraded,
            AudioEngineConstants.KEY_CONSECUTIVE: consecutive_errors,
            AudioEngineConstants.KEY_BYPASSED_NODES: list(summary.m_get_bypassed_ids()),
            AudioEngineConstants.KEY_FAILING_NODES: list(summary.m_get_failing_ids()),
            AudioEngineConstants.KEY_FAULTED_NODES: list(summary.m_get_faulted_nodes()),
        }
    except Exception:
        return {
            AudioEngineConstants.KEY_DEGRADED: True,
            AudioEngineConstants.KEY_CONSECUTIVE: consecutive_errors,
            AudioEngineConstants.KEY_BYPASSED_NODES: [],
            AudioEngineConstants.KEY_FAILING_NODES: [],
            AudioEngineConstants.KEY_FAULTED_NODES: [],
        }
    finally:
        pass


def Audio_Ensure_Input_Ring(
    in_ring: SpscRingBuffer | None,
    block_size: int,
) -> SpscRingBuffer:
    """Return an input ring buffer sized for at least 4 full engine blocks."""
    try:
        frames = block_size * RingBufferConstants.BLOCK_MULTIPLIER
        return SpscRingBuffer.s_Ensure(in_ring, max(RingBufferConstants.DEFAULT_CAPACITY, frames))
    except Exception:
        return SpscRingBuffer(capacity=RingBufferConstants.DEFAULT_CAPACITY)
    finally:
        pass


def Audio_Reset_Engine_Buffers(
    cfg: AudioEngineConfig,
    in_ring: SpscRingBuffer,
    browser_stream: BrowserAudioStreamService,
    loopback: LoopbackReferenceService,
    resampler: StreamingResampler,
    pipeline: AudioPipelineService,
    telemetry: TelemetryCollectorService,
    recorder: DualTrackRecorderService | None,
) -> tuple[SpscRingBuffer, np.ndarray, np.ndarray]:
    """Prepare all that depends on the rates and the block size; raises when that is impossible.

    Returns input ring, microphone buffer and reference buffer. A filter that refuses the rate
    is logged and stops nothing: a dead microphone would be worse than one bad filter.
    """
    block_size = cfg.m_get_buffer_size_samples()
    sample_rate = cfg.m_get_sample_rate()
    try:
        converted = resampler.m_configure(cfg.m_get_input_sample_rate(), sample_rate)
        if converted.m_is_err():
            raise RuntimeError(converted.m_get_message())
        sized_ring = Audio_Ensure_Input_Ring(in_ring, block_size)
        sized_ring.m_reset()
        browser_stream.m_set_sample_rate(sample_rate)
        scratch_in = np.zeros(block_size, dtype=np.float32)
        scratch_ref = np.zeros(block_size * 2, dtype=np.float32)
        captured = loopback.m_update_sample_rate(sample_rate=sample_rate, block_size=block_size)
        if captured.m_is_err():  # echo cancelling rests; the capture is retried on its own
            RuntimeLog.s_Warning(captured.m_get_message(), RuntimeEventCategory.DEVICE)
        filtered = pipeline.m_update_sample_rate(sample_rate)
        if filtered.m_is_err():
            RuntimeLog.s_Error(filtered.m_get_message(), RuntimeEventCategory.DSP)
        telemetry.m_update_stream_timing(sample_rate=sample_rate, buffer_size=block_size)
        if recorder is not None:
            # A block of a slow microphone grows on its way to the engine rate.
            block_frames = math.ceil(block_size * sample_rate / cfg.m_get_input_sample_rate())
            recorder.m_set_stream_format(sample_rate, block_frames)
        return (sized_ring, scratch_in, scratch_ref)
    except Exception as exc:
        raise RuntimeError(
            AudioEngineConstants.MSG_NOT_PREPARED.format(
                input_rate=cfg.m_get_input_sample_rate(), rate=sample_rate, reason=exc
            )
        ) from exc
    finally:
        pass


def Audio_Log_Error_Result(
    action: Callable[Params, ServiceResult[Data]],
) -> Callable[Params, ServiceResult[Data]]:
    """Decorate an engine action: an error it returns is logged, not only its new state."""
    try:

        @functools.wraps(action)
        def RunAndLog(*args: Params.args, **kwargs: Params.kwargs) -> ServiceResult[Data]:
            """Run the action and pass its result on."""
            try:
                result = action(*args, **kwargs)
                if result.m_is_err():
                    RuntimeLog.s_Error(
                        AudioEngineConstants.MSG_ACTION_FAILED.format(action=action.__name__.strip("_")),
                        RuntimeEventCategory.ENGINE,
                        reason=result.m_get_message(),
                    )
                return result
            except Exception:
                raise
            finally:
                pass

        return RunAndLog
    except Exception:
        raise
    finally:
        pass


def Audio_Close_Input(stream: IManagedAudioStream | None) -> bool:
    """Stop and close the microphone; one that stays open can block its next start: logged."""
    try:
        if stream is None:
            return True
        is_stopped = False
        with contextlib.suppress(Exception):
            is_stopped = stream.m_stop()
        is_closed = stream.m_close() and is_stopped
        if not is_closed:
            RuntimeLog.s_Warning(
                AudioEngineConstants.MSG_INPUT_NOT_CLOSED, RuntimeEventCategory.DEVICE
            )
        return is_closed
    except Exception:
        return False
    finally:
        pass


def Audio_Is_Worker_Alive(worker: threading.Thread | None) -> bool:
    """Return True while a DSP worker thread still exists and may be mid-block."""
    try:
        return worker is not None and worker.is_alive()
    except Exception:
        return False
    finally:
        pass


def Audio_Retire_Worker(
    worker: threading.Thread | None,
    executor: WorkerCommandExecutor,
    pipeline: AudioPipelineService,
) -> bool:
    """Join the stopping worker, detach it and stop node workers; False if it is stuck.

    A stuck worker stays attached, so node state keeps a single writer: it detaches
    itself (and drains the queue) when its block finishes. The node workers' stop is
    queued for that moment, so a held push-to-talk key is released without a retry.
    """
    try:
        if Audio_Is_Worker_Alive(worker) and worker is not None:
            worker.join(timeout=AudioEngineConstants.STOP_JOIN_TIMEOUT_S)
        if Audio_Is_Worker_Alive(worker):
            executor.m_post(lambda: ServiceResult.s_Ok(pipeline.m_stop_async_workers()))
            return False
        if worker is not None:
            executor.m_detach_worker(worker)
        executor.m_run_exclusive(pipeline.m_stop_async_workers)
        return True
    except Exception as exc:
        raise RuntimeError(f"Failed retiring DSP worker: {exc}") from exc
    finally:
        pass
