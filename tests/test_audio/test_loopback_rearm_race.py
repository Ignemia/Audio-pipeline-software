"""Loopback arm/disarm/retarget and sample-rate updates race the lock-free DSP read (plan 12-003).

``LoopbackReferenceService.m_read_aligned_block`` runs on the DSP worker without a lock while
HTTP threads retarget, disarm and re-rate the service under its RLock. The probe also wraps the
pull steps, because the clock synchronizer contains their exceptions: a contained exception is
still a race and must not happen.
"""

import threading
import time

import numpy as np
import pytest

from src.audio import (
    ILoopbackStream,
    LoopbackClockSynchronizer,
    LoopbackDeviceInfo,
    LoopbackReferenceService,
    WasapiLoopbackConstants,
)
from src.audio.loopback_reference_service.enums import LoopbackCaptureState
from src.diagnostics import RuntimeLog
from src.dsp_core import ServiceResult
from tests.support.reconfigure_race_constants import ReconfigureRaceConstants as C
from tests.support.tone_loopback_factory import ToneLoopbackFactory


class TestLoopbackRearmRace:
    """Control-path changes never disturb the worker-side loopback pull."""

    HELPERS: tuple[str, ...] = (
        "_LoopbackClockSynchronizer__m_convert_block",
        "_LoopbackClockSynchronizer__m_prime",
    )

    @classmethod
    def c_WrapHelpers(cls, monkeypatch: pytest.MonkeyPatch, hidden: list[str]) -> bool:
        """Record any exception raised inside the pull steps before it is contained."""
        try:
            for name in cls.HELPERS:
                original = getattr(LoopbackClockSynchronizer, name)

                def recording(*args: object, _orig: object = original, **kwargs: object) -> object:
                    """Forward to the helper and record a raised exception."""
                    try:
                        assert callable(_orig)
                        return _orig(*args, **kwargs)
                    except Exception as exc:
                        hidden.append(f"{type(exc).__name__}: {exc}")
                        raise
                    finally:
                        pass

                monkeypatch.setattr(LoopbackClockSynchronizer, name, recording)
            return True
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_ReadLoop(
        svc: LoopbackReferenceService, stop: threading.Event, stats: dict[str, float]
    ) -> bool:
        """Act as the DSP worker: pull blocks and check every one is finite and in range."""
        try:
            dst = np.zeros(C.READ_CAPACITY, dtype=np.float32)
            while not stop.is_set():
                try:
                    stats["active"] += float(
                        svc.m_read_aligned_block(dst, C.READ_COUNT).m_has_signal()
                    )
                    stats["reads"] += 1.0
                    block = dst[: C.READ_COUNT]
                    if not np.all(np.isfinite(block)):
                        stats["nonfinite"] += 1.0
                    stats["max_abs"] = max(stats["max_abs"], float(np.max(np.abs(block))))
                except Exception:
                    stats["escaped"] += 1.0
            return True
        except Exception:
            raise
        finally:
            pass

    def test_loopback_arming_and_sample_rate_update_are_single_writer(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """T-M12-003-04: arm/disarm/retarget/rate change while pulling never raises or corrupts."""
        hidden: list[str] = []
        assert self.c_WrapHelpers(monkeypatch, hidden)
        svc = LoopbackReferenceService(
            factory=ToneLoopbackFactory(), sample_rate=C.SAMPLE_RATE, block_size=C.BLOCK
        )
        stop = threading.Event()
        stats = {"reads": 0.0, "active": 0.0, "nonfinite": 0.0, "max_abs": 0.0, "escaped": 0.0}
        reader = threading.Thread(target=self.c_ReadLoop, args=(svc, stop, stats), daemon=True)
        try:
            assert svc.m_start_capture(ToneLoopbackFactory.ENDPOINT_A).m_is_ok()
            reader.start()
            time.sleep(C.WARMUP_S)
            cycles = 0
            deadline = time.monotonic() + C.PROBE_S
            while time.monotonic() < deadline:
                assert svc.m_start_capture(ToneLoopbackFactory.ENDPOINT_B).m_is_ok()
                assert svc.m_update_sample_rate(*C.RATES[0]).m_is_ok()
                assert svc.m_stop()
                assert svc.m_start_capture(ToneLoopbackFactory.ENDPOINT_A).m_is_ok()
                assert svc.m_update_sample_rate(*C.RATES[1]).m_is_ok()
                cycles += 1
            stop.set()
            reader.join(timeout=C.JOIN_S)
            assert not reader.is_alive()
            assert cycles > 0
            assert stats["reads"] > 0 and stats["active"] > 0
            assert hidden == []
            assert stats["escaped"] == 0
            assert stats["nonfinite"] == 0
            assert stats["max_abs"] <= C.MAX_ABS
        except Exception:
            raise
        finally:
            stop.set()
            svc.m_stop()

    def test_a_thread_that_windows_held_does_not_come_back_after_the_stop(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The stop gave up waiting; the late thread must not report a running capture."""
        may_answer = threading.Event()
        factory = ToneLoopbackFactory()
        list_devices = factory.m_list_render_devices

        def answer_late() -> ServiceResult[list[LoopbackDeviceInfo]]:
            """Hold the capture thread while it asks for the name of the speaker."""
            assert may_answer.wait(30.0)
            return list_devices()

        svc = LoopbackReferenceService(factory, C.SAMPLE_RATE, C.BLOCK)
        try:
            monkeypatch.setattr(WasapiLoopbackConstants, "OPEN_WAIT_TIMEOUT_S", 0.05)
            monkeypatch.setattr(WasapiLoopbackConstants, "STOP_JOIN_TIMEOUT_S", 0.05)
            monkeypatch.setattr(factory, "m_list_render_devices", answer_late)
            assert svc.m_start_capture(ToneLoopbackFactory.ENDPOINT_A).m_is_err()
            held = svc.m_get_thread()
            assert held is not None
            assert svc.m_stop()
            may_answer.set()
            held.join(timeout=30.0)
            assert not held.is_alive()
            assert not svc.m_is_enabled()
        except Exception:
            raise
        finally:
            may_answer.set()
            svc.m_stop()

    def test_the_next_capture_waits_for_a_thread_that_windows_holds(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """QUALITY-AUDIO-08: never two at once, and the old one cannot end the new one."""
        is_held, may_answer = threading.Event(), threading.Event()
        factory = ToneLoopbackFactory()
        open_stream = factory.m_open_loopback
        opened: list[str] = []

        def note_opening(endpoint_id: str) -> ServiceResult[ILoopbackStream]:
            """Remember which speaker is opened."""
            try:
                opened.append(endpoint_id)
                return open_stream(endpoint_id)
            except Exception:
                raise
            finally:
                pass

        def answer_late() -> str:
            """Hold the capture thread while it asks for the default speaker."""
            try:
                is_held.set()
                assert may_answer.wait(30.0)
                return ToneLoopbackFactory.ENDPOINT_B
            except Exception:
                raise
            finally:
                pass

        svc = LoopbackReferenceService(factory, C.SAMPLE_RATE, C.BLOCK)
        try:
            monkeypatch.setattr(WasapiLoopbackConstants, "STOP_JOIN_TIMEOUT_S", 0.05)
            monkeypatch.setattr(WasapiLoopbackConstants, "DEFAULT_CHECK_INTERVAL_S", 0.0)
            monkeypatch.setattr(WasapiLoopbackConstants, "REOPEN_WAIT_FIRST_S", 0.01)
            monkeypatch.setattr(factory, "m_open_loopback", note_opening)
            assert svc.m_start_capture().m_is_ok()
            held = svc.m_get_thread()
            assert held is not None
            monkeypatch.setattr(factory, "m_get_default_endpoint_id", answer_late)
            assert is_held.wait(30.0)
            waiting = svc.m_start_capture(ToneLoopbackFactory.ENDPOINT_A)
            assert waiting.m_get_message() == WasapiLoopbackConstants.MSG_OPEN_SLOW
            assert svc.m_get_status_dict()["state"] == LoopbackCaptureState.LOST.value
            assert opened == [WasapiLoopbackConstants.DEFAULT_ENDPOINT_ID]

            may_answer.set()
            held.join(timeout=30.0)
            assert not held.is_alive()
            deadline = time.monotonic() + 30.0
            while not svc.m_is_enabled() and time.monotonic() < deadline:
                time.sleep(0.01)
            assert svc.m_get_status_dict()["state"] == LoopbackCaptureState.RUNNING.value
            assert opened[1:] == [ToneLoopbackFactory.ENDPOINT_A]
            assert svc.m_stop()
            assert svc.m_start_capture(ToneLoopbackFactory.ENDPOINT_B).m_is_ok()
        except Exception:
            raise
        finally:
            may_answer.set()
            svc.m_stop()

    @staticmethod
    def c_WaitForState(svc: LoopbackReferenceService, state: LoopbackCaptureState) -> bool:
        """Wait until the status reports state; False when it does not within 30 s."""
        try:
            deadline = time.monotonic() + 30.0
            while time.monotonic() < deadline:
                if svc.m_get_status_dict()["state"] == state.value:
                    return True
                time.sleep(0.01)
            return False
        except Exception:
            raise
        finally:
            pass

    def test_a_capture_that_windows_never_ends_does_not_block_the_others(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """NEW-42: another speaker is captured after a while; the late thread changes nothing."""
        is_held, may_answer = threading.Event(), threading.Event()
        factory = ToneLoopbackFactory()
        lines: list[str] = []

        def answer_late() -> str:
            """Hold the capture thread while it asks for the default speaker."""
            try:
                is_held.set()
                assert may_answer.wait(60.0)
                return ToneLoopbackFactory.ENDPOINT_B
            except Exception:
                raise
            finally:
                pass

        svc = LoopbackReferenceService(factory, C.SAMPLE_RATE, C.BLOCK)
        try:
            monkeypatch.setattr(
                RuntimeLog, "s_Warning", lambda message, *_args, **_fields: lines.append(message)
            )
            monkeypatch.setattr(WasapiLoopbackConstants, "STOP_JOIN_TIMEOUT_S", 0.05)
            monkeypatch.setattr(WasapiLoopbackConstants, "HELD_WAIT_MAX_S", 0.05)
            monkeypatch.setattr(WasapiLoopbackConstants, "DEFAULT_CHECK_INTERVAL_S", 0.0)
            monkeypatch.setattr(WasapiLoopbackConstants, "REOPEN_WAIT_FIRST_S", 0.01)
            assert svc.m_start_capture().m_is_ok()
            held = svc.m_get_thread()
            assert held is not None
            monkeypatch.setattr(factory, "m_get_default_endpoint_id", answer_late)
            assert is_held.wait(30.0)
            svc.m_start_capture(ToneLoopbackFactory.ENDPOINT_A)
            assert self.c_WaitForState(svc, LoopbackCaptureState.RUNNING)
            assert held.is_alive()
            assert WasapiLoopbackConstants.MSG_FORMER_HELD in lines

            may_answer.set()
            held.join(timeout=30.0)
            assert not held.is_alive()
            assert svc.m_is_enabled()
            assert svc.m_get_status_dict()["state"] == LoopbackCaptureState.RUNNING.value
        except Exception:
            raise
        finally:
            may_answer.set()
            svc.m_stop()

    def test_a_speaker_slow_to_open_says_why_it_is_silent(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Nothing is called lost before the wait is over; then the status names the reason."""
        may_answer = threading.Event()
        factory = ToneLoopbackFactory()
        open_stream = factory.m_open_loopback
        while_opening: list[dict[str, object]] = []

        def open_late(endpoint_id: str) -> ServiceResult[ILoopbackStream]:
            """Hold the capture thread while it opens the speaker."""
            try:
                while_opening.append(svc.m_get_status_dict())
                assert may_answer.wait(60.0)
                return open_stream(endpoint_id)
            except Exception:
                raise
            finally:
                pass

        svc = LoopbackReferenceService(factory, C.SAMPLE_RATE, C.BLOCK)
        try:
            monkeypatch.setattr(WasapiLoopbackConstants, "OPEN_WAIT_TIMEOUT_S", 0.05)
            monkeypatch.setattr(factory, "m_open_loopback", open_late)
            assert svc.m_start_capture(ToneLoopbackFactory.ENDPOINT_A).m_is_err()
            assert while_opening[0]["state"] == LoopbackCaptureState.OPENING.value
            assert while_opening[0]["reason"] == ""
            status = svc.m_get_status_dict()
            assert status["state"] == LoopbackCaptureState.LOST.value
            assert status["reason"] == WasapiLoopbackConstants.MSG_OPEN_SLOW

            may_answer.set()
            assert self.c_WaitForState(svc, LoopbackCaptureState.RUNNING)
            assert svc.m_get_status_dict()["reason"] == ""
        except Exception:
            raise
        finally:
            may_answer.set()
            svc.m_stop()
