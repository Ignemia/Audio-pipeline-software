"""Diagnostics formatting, endpoint cleanup, and lifecycle helpers for AudioEngineService."""

import contextlib
import threading
from collections.abc import Callable

import numpy as np

from src.audio.audio_engine_config import AudioEngineConfig
from src.audio.audio_engine_constants import AudioEngineConstants
from src.audio.dual_track_recorder_service import DualTrackRecorderService
from src.audio.enums import AudioEngineStatus, MonitorOutputTarget
from src.audio.hardware_output_bus import HardwareOutputBus
from src.audio.i_managed_audio_stream import IManagedAudioStream
from src.audio.loopback_reference_service import LoopbackReferenceService
from src.audio.ring_buffer_constants import RingBufferConstants
from src.audio.ring_buffer_metrics import RingBufferMetrics
from src.audio.spsc_ring_buffer import SpscRingBuffer
from src.audio.wasapi_loopback_constants import WasapiLoopbackConstants
from src.audio.worker_command_executor import WorkerCommandExecutor
from src.dsp_core import ServiceResult
from src.dsp_graph import AudioPipelineService, PipelineFaultSummary
from src.dsp_math import StreamingResampler
from src.visualizer import TelemetryCollectorService
from src.win32 import AudioThreadPriority


def Audio_Process_Engine_Block(
    cfg: AudioEngineConfig,
    in_ring: SpscRingBuffer,
    scratch_in: np.ndarray,
    scratch_ref: np.ndarray,
    resampler: StreamingResampler,
    loopback: LoopbackReferenceService,
    pipeline: AudioPipelineService,
    recorder: DualTrackRecorderService | None,
    browser_stream: object,
    output_bus: HardwareOutputBus,
    telemetry: TelemetryCollectorService,
    ring_metrics: dict[str, RingBufferMetrics],
) -> np.ndarray:
    """Pull mic+loopback audio, run DSP DAG, route monitor/recorder, and emit telemetry."""
    import time

    try:
        in_ring.m_read_into(scratch_in)
        raw_norm = resampler.m_process(scratch_in)
        ref_len = int(raw_norm.shape[0])
        next_ref = (
            scratch_ref
            if scratch_ref.shape[0] >= ref_len
            else np.zeros(ref_len, dtype=np.float32)
        )
        ref_view = next_ref[:ref_len]
        ref_has_signal = loopback.m_read_aligned_block(ref_view, ref_len)

        t_start = time.perf_counter_ns()
        block_out = pipeline.m_process_block(
            raw_norm, far_end_reference=ref_view, ref_has_signal=ref_has_signal
        )
        total_ns = time.perf_counter_ns() - t_start
        monitor_buf = block_out.m_get_monitor_buffer()

        monitor_on = cfg.m_is_monitor_enabled()
        target = cfg.m_get_monitor_target()
        # D6 (Task 21-002A): recording, browser monitor and hardware outputs run concurrently.
        if recorder is not None and recorder.m_is_recording():
            recorder.m_push_aligned_pair(raw_norm, monitor_buf)
        if monitor_on and target == MonitorOutputTarget.BROWSER_PAGE:
            push_monitor_block = getattr(browser_stream, "m_push_monitor_block", None)
            if callable(push_monitor_block):
                push_monitor_block(monitor_buf)
        hw_monitor = (
            monitor_buf if monitor_on and target == MonitorOutputTarget.HARDWARE_DEVICE else None
        )
        output_bus.m_push(block_out.m_get_master_buffer(), hw_monitor)

        telemetry.m_collect_cycle(
            input_buffer=raw_norm,
            output_buffer=monitor_buf,
            total_dsp_ns=total_ns,
            executed_nodes=block_out.m_get_executed_nodes(),
            ring_metrics=ring_metrics,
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


def Audio_Clean_Endpoint_Id(endpoint_id: str) -> str:
    """Normalize speaker loopback endpoint identifier, falling back to 'default'."""
    try:
        return (
            endpoint_id.strip()
            if endpoint_id and endpoint_id.strip()
            else WasapiLoopbackConstants.DEFAULT_ENDPOINT_ID
        )
    except Exception:
        return WasapiLoopbackConstants.DEFAULT_ENDPOINT_ID
    finally:
        pass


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
        required = SpscRingBuffer.c_NextPowerOfTwo(
            max(
                RingBufferConstants.DEFAULT_CAPACITY,
                block_size * AudioEngineConstants.INPUT_RING_BLOCK_MULTIPLIER,
            )
        )
        if in_ring is not None and in_ring.m_get_capacity() == required:
            return in_ring
        return SpscRingBuffer(capacity=required)
    except Exception:
        return SpscRingBuffer(capacity=RingBufferConstants.DEFAULT_CAPACITY)
    finally:
        pass


def Audio_Reset_Engine_Buffers(
    cfg: AudioEngineConfig,
    in_ring: SpscRingBuffer,
    browser_stream: object,
    loopback: LoopbackReferenceService,
    resampler: StreamingResampler,
    pipeline: AudioPipelineService,
    telemetry: TelemetryCollectorService,
    recorder: DualTrackRecorderService | None,
) -> tuple[SpscRingBuffer, np.ndarray, np.ndarray]:
    """Re-initialize pre-allocated buffers, resampler, and timing metadata."""
    block_size = cfg.m_get_buffer_size_samples()
    sample_rate = cfg.m_get_sample_rate()
    try:
        sized_ring = Audio_Ensure_Input_Ring(in_ring, block_size)
        sized_ring.m_reset()
        set_sample_rate = getattr(browser_stream, "m_set_sample_rate", None)
        if callable(set_sample_rate):
            set_sample_rate(sample_rate)
        scratch_in = np.zeros(block_size, dtype=np.float32)
        scratch_ref = np.zeros(block_size * 2, dtype=np.float32)
        loopback.m_update_sample_rate(sample_rate=sample_rate, block_size=block_size)
        resampler.m_configure(src_rate=cfg.m_get_input_sample_rate(), dst_rate=sample_rate)
        pipeline.m_update_sample_rate(sample_rate)
        telemetry.m_update_stream_timing(sample_rate=sample_rate, buffer_size=block_size)
        if recorder is not None:
            recorder.m_set_sample_rate(sample_rate)
        return (sized_ring, scratch_in, scratch_ref)
    except Exception:
        return (
            in_ring,
            np.zeros(block_size, dtype=np.float32),
            np.zeros(block_size * 2, dtype=np.float32),
        )
    finally:
        pass


def Audio_Close_Stream_Handles(stream: IManagedAudioStream | None) -> bool:
    """Stop and close managed audio stream handle safely."""
    try:
        if stream is None:
            return False
        with contextlib.suppress(Exception):
            stream.m_stop()
        with contextlib.suppress(Exception):
            stream.m_close()
        return True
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


def Audio_Owes_Audio(status: AudioEngineStatus) -> bool:
    """Return True when a reconfigure must end with running audio (running, or input lost)."""
    try:
        return status in (AudioEngineStatus.RUNNING, AudioEngineStatus.INPUT_LOST)
    except Exception:
        return False
    finally:
        pass


def Audio_Stuck_Status(end_status: AudioEngineStatus) -> AudioEngineStatus:
    """Return the status after a stuck stop: keep INPUT_LOST so reconnect retries."""
    try:
        if end_status == AudioEngineStatus.INPUT_LOST:
            return end_status
        return AudioEngineStatus.ERROR
    except Exception:
        return AudioEngineStatus.ERROR
    finally:
        pass
