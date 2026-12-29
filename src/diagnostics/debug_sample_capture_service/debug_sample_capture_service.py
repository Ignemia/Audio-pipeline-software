"""On-request audio capture: arm on the control thread, copy on the audio thread, write off it."""

import threading
import time
from collections.abc import Callable, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np

from src.common import PeriodicWorker
from src.diagnostics.debug_sample_manifest import DebugSampleManifest
from src.diagnostics.debug_sample_store import DebugSampleStore, WavWriter
from src.diagnostics.diagnostics_constants import DiagnosticsConstants
from src.diagnostics.enums import RuntimeEventCategory, SampleCaptureState
from src.diagnostics.runtime_log import RuntimeLog
from src.dsp_core import (
    DspBaseConstants,
    IAudioTapSink,
    ServiceResult,
    StatusCode,
    TimeUnitConstants,
)

TelemetryProvider = Callable[[int], list[dict[str, Any]]]
LogWindowProvider = Callable[[int, int], list[str]]


class DebugSampleCaptureService(IAudioTapSink):
    """Single-flight capture implementing IAudioTapSink; EXPERIMENTAL, see TELEMETRY_RISK_NOTICE.

    The control thread allocates one float32 array per tap, then sets the armed flag last. The audio
    thread only copies slices into those arrays (no allocation, no lock). A writer thread polls,
    attaches telemetry and the log window and gives the capture to DebugSampleStore.
    A capture that cannot finish (deadline, stop, rate change) keeps the audio collected so far.
    """

    THREAD_NAME: str = "DebugSampleCaptureWriter"
    JOIN_TIMEOUT_S: float = 1.0

    def __init__(
        self,
        samples_dir: Path,
        wav_writer: WavWriter,
        min_seconds: float = DiagnosticsConstants.CAPTURE_MIN_SECONDS,
        max_seconds: float = DiagnosticsConstants.CAPTURE_MAX_SECONDS,
        margin_s: float = DiagnosticsConstants.CAPTURE_TIMEOUT_MARGIN_S,
        poll_s: float = DiagnosticsConstants.CAPTURE_POLL_S,
        retention_bytes: int = DiagnosticsConstants.SAMPLES_MAX_TOTAL_BYTES,
        log_preroll_s: float = DiagnosticsConstants.CAPTURE_LOG_PREROLL_S,
    ) -> None:
        """Bind the output directory, the injected WAV writer and the (testable) limits."""
        try:
            self.__m_store: DebugSampleStore = DebugSampleStore(
                samples_dir, wav_writer, retention_bytes
            )
            self.__m_min_seconds: float = min_seconds
            self.__m_max_seconds: float = max_seconds
            self.__m_margin_s: float = margin_s
            preroll_s = max(0.0, log_preroll_s)
            self.__m_log_preroll_ns: int = int(preroll_s * TimeUnitConstants.NS_PER_SEC)
            self.__m_armed: bool = False
            self.__m_slots: dict[str, int] = {}
            self.__m_buffers: list[np.ndarray] = []
            self.__m_positions: list[int] = []
            self.__m_active: DebugSampleManifest | None = None
            self.__m_deadline: float = 0.0
            self.__m_start_mono_ns: int = 0
            self.__m_start_wall_ns: int = 0
            self.__m_lock: threading.Lock = threading.Lock()
            self.__m_worker: PeriodicWorker = PeriodicWorker(
                self.THREAD_NAME, poll_s, self.m_poll_once
            )
            self.__m_telemetry_provider: TelemetryProvider | None = None
            self.__m_log_provider: LogWindowProvider | None = None
            self.__m_rate_provider: Callable[[], int] | None = None
        except Exception:
            raise
        finally:
            pass

    def m_set_providers(
        self,
        telemetry: TelemetryProvider | None,
        log_window: LogWindowProvider | None,
        sample_rate: Callable[[], int] | None = None,
    ) -> bool:
        """Install the manifest sources and the engine rate that ends a capture on a change."""
        try:
            self.__m_telemetry_provider = telemetry
            self.__m_log_provider = log_window
            self.__m_rate_provider = sample_rate
            return True
        except Exception:
            return False
        finally:
            pass

    def m_is_armed(self) -> bool:
        """Return the armed flag (audio thread: plain read)."""
        try:
            return self.__m_armed
        except Exception:
            return False
        finally:
            pass

    def m_offer(self, tap_id: str, block: np.ndarray) -> bool:
        """Audio thread: copy a slice into the preallocated array of this tap (no allocation)."""
        try:
            slot = self.__m_slots.get(tap_id)
            if slot is None:
                return False
            buf = self.__m_buffers[slot]
            pos = self.__m_positions[slot]
            copy_count = min(block.shape[0], buf.shape[0] - pos)
            if copy_count <= 0:
                return False
            buf[pos : pos + copy_count] = block[:copy_count]
            self.__m_positions[slot] = pos + copy_count
            return True
        except Exception:
            return False
        finally:
            pass

    def m_request_capture(
        self,
        taps: Sequence[str],
        seconds: float,
        label: str,
        known_taps: frozenset[str],
        sample_rate: int,
        context: dict[str, Any],
    ) -> ServiceResult[DebugSampleManifest]:
        """Validate, allocate buffers on this (control) thread, then arm the tap sink last."""
        try:
            unique = tuple(dict.fromkeys(taps))
            allowed = known_taps | {DspBaseConstants.TAP_RAW_ID}
            if not unique or len(unique) > DiagnosticsConstants.CAPTURE_MAX_TAPS:
                return self.__m_invalid(
                    f"Between 1 and {DiagnosticsConstants.CAPTURE_MAX_TAPS} taps are required"
                )
            unknown = [t for t in unique if t not in allowed]
            if unknown:
                return self.__m_invalid(f"Unknown tap(s): {', '.join(unknown)}")
            if not self.__m_min_seconds <= seconds <= self.__m_max_seconds:
                return self.__m_invalid(
                    f"seconds must be between {self.__m_min_seconds} and {self.__m_max_seconds}"
                )
            if sample_rate <= 0:
                return self.__m_invalid("Engine sample rate unavailable")
            with self.__m_lock:
                active = self.__m_active
                if active is not None and active.m_get_state() in (
                    SampleCaptureState.ARMED,
                    SampleCaptureState.WRITING,
                ):
                    return self.__m_invalid("A capture is already active")
                frames = max(1, round(seconds * sample_rate))
                manifest = DebugSampleManifest(
                    self.__m_store.m_make_id(label),
                    label,
                    datetime.now(UTC).isoformat(timespec="seconds"),
                    seconds,
                    sample_rate,
                    unique,
                    context,
                )
                self.__m_buffers = [np.zeros(frames, dtype=np.float32) for _ in unique]
                self.__m_positions = [0 for _ in unique]
                self.__m_slots = {tap: i for i, tap in enumerate(unique)}
                self.__m_active = manifest
                self.__m_deadline = time.monotonic() + seconds + self.__m_margin_s
                self.__m_start_mono_ns = time.perf_counter_ns()
                self.__m_start_wall_ns = time.time_ns()
                self.__m_armed = True
                return ServiceResult.s_Ok(manifest)
        except Exception as exc:
            return ServiceResult.s_Err(f"Capture request failed: {exc}")
        finally:
            pass

    def __m_invalid(self, message: str) -> ServiceResult[DebugSampleManifest]:
        """Build an INVALID_PARAMETER result."""
        try:
            return ServiceResult.s_Err(message, code=StatusCode.INVALID_PARAMETER)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc))
        finally:
            pass

    def __m_log_result(
        self,
        manifest: DebugSampleManifest,
        state: SampleCaptureState,
        error: str,
        frames: dict[str, int],
        folder: Path,
    ) -> bool:
        """Write one runtime log entry for the finished capture (ERROR when it failed)."""
        try:
            fields = {"taps": list(manifest.m_get_taps()), "frames": frames, "folder": str(folder)}
            message = f"capture {state.value}: {manifest.m_get_capture_id()}"
            if error:
                category = RuntimeEventCategory.PROBE
                return RuntimeLog.s_Error(message, category, error=error, **fields)
            return RuntimeLog.s_Info(message, RuntimeEventCategory.PROBE, **fields)
        except Exception:
            return False
        finally:
            pass

    def __m_has_rate_changed(self, manifest: DebugSampleManifest) -> bool:
        """Return True when the engine now runs at another rate than the capture was armed with."""
        try:
            if self.__m_rate_provider is None:
                return False
            rate = self.__m_rate_provider()
            return rate > 0 and rate != manifest.m_get_sample_rate()
        except Exception:
            return False
        finally:
            pass

    def __m_take_job(
        self, forced_failure: str
    ) -> tuple[DebugSampleManifest, str, list[str], list[np.ndarray]] | None:
        """Under the lock: decide whether the active capture is complete, failed or still running.

        Disarms the tap and moves the manifest to WRITING so every later request is refused while
        the (slow) file writing runs outside the lock. The buffers are cut to the frames received.
        """
        try:
            manifest = self.__m_active
            if manifest is None or manifest.m_get_state() != SampleCaptureState.ARMED:
                return None
            failure = forced_failure
            if not failure and self.__m_has_rate_changed(manifest):
                failure = "the sample rate changed during the capture"
            if not failure:
                complete = all(
                    pos >= buf.shape[0]
                    for pos, buf in zip(self.__m_positions, self.__m_buffers, strict=True)
                )
                if not complete:
                    if time.monotonic() <= self.__m_deadline:
                        return None
                    failure = "timed out waiting for audio (is the audio engine running?)"
            self.__m_armed = False
            manifest.m_set_state(SampleCaptureState.WRITING)
            names = list(manifest.m_get_taps())
            buffers = [
                buf[:pos] for pos, buf in zip(self.__m_positions, self.__m_buffers, strict=True)
            ]
            self.__m_buffers, self.__m_positions, self.__m_slots = [], [], {}
            return (manifest, failure, names, buffers)
        except Exception:
            return None
        finally:
            pass

    def __m_finish(
        self,
        manifest: DebugSampleManifest,
        failure: str,
        tap_names: list[str],
        buffers: list[np.ndarray],
    ) -> bool:
        """Store the WAVs and the manifest, then enforce retention (no lock held)."""
        folder = self.__m_store.m_get_folder(manifest.m_get_capture_id())
        try:
            tracks = self.__m_store.m_write_tracks(manifest, tap_names, buffers)
            error = tracks.m_get_message() if tracks.m_is_err() else failure
            frames_written = tracks.m_get_data() or {}
            end_wall = time.time_ns()
            telemetry = (
                self.__m_telemetry_provider(self.__m_start_mono_ns)
                if self.__m_telemetry_provider is not None
                else []
            )
            excerpt = (
                self.__m_log_provider(self.__m_start_wall_ns - self.__m_log_preroll_ns, end_wall)
                if self.__m_log_provider is not None
                else []
            )
            manifest.m_set_results(frames_written, telemetry, excerpt)
            state = SampleCaptureState.FAILED if error else SampleCaptureState.DONE
            self.__m_store.m_write_manifest(manifest, state, error)
            # Publish the final state LAST: pollers (the API, tests) treat DONE/FAILED as
            # "everything is recorded", so the file and the log entry must exist by then.
            self.__m_log_result(manifest, state, error, frames_written, folder)
            manifest.m_set_state(state, error)
            return state == SampleCaptureState.DONE
        except Exception as exc:
            failure_text = f"capture finalisation failed: {exc}"
            self.__m_log_result(manifest, SampleCaptureState.FAILED, failure_text, {}, folder)
            manifest.m_set_state(SampleCaptureState.FAILED, failure_text)
            return False
        finally:
            self.__m_store.m_enforce_limit(manifest.m_get_capture_id())

    def m_poll_once(self) -> bool:
        """Writer thread step: finish a complete capture, or fail one that cannot complete."""
        try:
            with self.__m_lock:
                job = self.__m_take_job("")
            if job is None:
                return False
            return self.__m_finish(*job)
        except Exception:
            return False
        finally:
            pass

    def m_start(self) -> bool:
        """Start the writer thread (idempotent)."""
        try:
            return self.__m_worker.m_start().m_is_ok()
        except Exception:
            return False
        finally:
            pass

    def m_stop(self) -> bool:
        """Disarm, fail an unfinished capture, and join the writer thread."""
        try:
            stopped = self.__m_worker.m_stop(self.JOIN_TIMEOUT_S)
            with self.__m_lock:
                self.__m_armed = False
                job = self.__m_take_job("stopped before the capture completed")
            if job is not None:
                self.__m_finish(*job)
            return stopped.m_is_ok()
        except Exception:
            return False
        finally:
            pass

    def m_get_capture(self, capture_id: str) -> ServiceResult[DebugSampleManifest]:
        """Return the active capture or the manifest stored on disk."""
        try:
            with self.__m_lock:
                active = self.__m_active
                if active is not None and active.m_get_capture_id() == capture_id:
                    return ServiceResult.s_Ok(active)
            return self.__m_store.m_find(capture_id)
        except Exception as exc:
            return ServiceResult.s_Err(f"Capture lookup failed: {exc}")
        finally:
            pass

    def m_list_captures(self) -> list[DebugSampleManifest]:
        """Return stored and active captures, newest first."""
        try:
            found = self.__m_store.m_list()
            with self.__m_lock:
                if self.__m_active is not None:
                    found[self.__m_active.m_get_capture_id()] = self.__m_active
            return [found[k] for k in sorted(found, reverse=True)]
        except Exception:
            return []
        finally:
            pass
