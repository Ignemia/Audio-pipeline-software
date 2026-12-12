"""Loopback arm/disarm/retarget and sample-rate updates race the lock-free DSP read (plan 12-003).

``LoopbackReferenceService.m_read_aligned_block`` runs on the DSP worker without a lock while
HTTP threads retarget, disarm and re-rate the service under its RLock. The probe also wraps the
pull helpers, because the service contains their exceptions: a contained exception is still a
race and must not happen.
"""

import threading
import time

import numpy as np
import pytest

import src.audio.loopback_reference_service.loopback_reference_service as loopback_module
from src.audio import LoopbackReferenceService
from tests.support.reconfigure_race_constants import ReconfigureRaceConstants as C
from tests.support.tone_loopback_factory import ToneLoopbackFactory


class TestLoopbackRearmRace:
    """Control-path changes never disturb the worker-side loopback pull."""

    HELPERS: tuple[str, ...] = (
        "Audio_Pull_Periodic_Resampled",
        "Audio_Pull_Unperiodic_Compat",
        "Audio_Prime_Drift_If_Ready",
    )

    @classmethod
    def c_WrapHelpers(cls, monkeypatch: pytest.MonkeyPatch, hidden: list[str]) -> bool:
        """Record any exception raised inside the pull helpers before the service contains it."""
        try:
            for name in cls.HELPERS:
                original = getattr(loopback_module, name)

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

                monkeypatch.setattr(loopback_module, name, recording)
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
                    stats["active"] += float(svc.m_read_aligned_block(dst, C.READ_COUNT))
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
            assert svc.m_set_target_device(ToneLoopbackFactory.ENDPOINT_A, True).m_is_ok()
            reader.start()
            time.sleep(C.WARMUP_S)
            cycles = 0
            deadline = time.monotonic() + C.PROBE_S
            while time.monotonic() < deadline:
                assert svc.m_set_target_device(ToneLoopbackFactory.ENDPOINT_B, True).m_is_ok()
                assert svc.m_update_sample_rate(*C.RATES[0])
                assert svc.m_set_target_device(ToneLoopbackFactory.ENDPOINT_B, False).m_is_ok()
                assert svc.m_set_target_device(ToneLoopbackFactory.ENDPOINT_A, True).m_is_ok()
                assert svc.m_update_sample_rate(*C.RATES[1])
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
