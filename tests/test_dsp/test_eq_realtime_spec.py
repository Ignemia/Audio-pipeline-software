"""M14 T07: changes during audio (EQ-R12)."""

import threading
import time
from typing import Any

import numpy as np
import pytest

from tests.support.eq_probe import EqProbe
from tests.support.milestone_plan_loader import MilestonePlanLoader


class TestEqRealtimeSpec:
    """Click, settling, threading and latency."""

    CHANGE_AT: int = 100 * 128
    TOTAL: int = 300 * 128
    SETTLE: int = 2880

    @classmethod
    def c_Sine(cls) -> np.ndarray:
        """A 1 kHz tone."""
        try:
            t = np.arange(cls.TOTAL) / EqProbe.RATE
            return (0.1 * np.sin(2.0 * np.pi * 1000.0 * t)).astype(np.float32)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Rms(x: np.ndarray) -> float:
        """Root mean square."""
        try:
            return float(np.sqrt(np.mean(np.square(x, dtype=np.float64))))
        except Exception:
            raise
        finally:
            pass

    @classmethod
    def c_RunWithChange(cls, node: Any, gains: list[float]) -> np.ndarray:
        """Play the tone and change the curve on a block boundary."""
        try:
            tone = cls.c_Sine()
            first = EqProbe.c_Run(node, tone[: cls.CHANGE_AT])
            assert node.m_apply_parameter_batch({"gains": gains}).m_is_ok()
            return np.concatenate([first, EqProbe.c_Run(node, tone[cls.CHANGE_AT :])])
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(("start_db", "end_db"), [(0.0, 12.0), (12.0, -18.0), (-18.0, 0.0)])
    def test_r12_no_click_and_settles_in_60_ms(self, start_db: float, end_db: float) -> None:
        """EQ-R12: bounded sample steps; new level within 0.5 dB after 60 ms."""
        try:
            start = [start_db if i == 5 else 0.0 for i in range(10)]
            end = [end_db if i == 5 else 0.0 for i in range(10)]
            out = self.c_RunWithChange(EqProbe.c_Configured(list(EqProbe.BANDS_10), start), end)
            before = out[self.CHANGE_AT // 2 : self.CHANGE_AT]
            after = out[-self.CHANGE_AT :]
            steady = max(np.max(np.abs(np.diff(before))), np.max(np.abs(np.diff(after))))
            assert (
                np.max(np.abs(np.diff(out[self.CHANGE_AT - 1 : -self.CHANGE_AT]))) <= 1.5 * steady
            )
            settled = out[self.CHANGE_AT + self.SETTLE : self.CHANGE_AT + 2 * self.SETTLE]
            if end_db == -18.0:
                assert self.c_Rms(settled) <= self.c_Rms(before) * 10 ** (-40.0 / 20.0)
            else:
                assert abs(20.0 * np.log10(self.c_Rms(settled) / self.c_Rms(after))) <= 0.5
        except Exception:
            raise
        finally:
            pass

    def test_r12_filters_are_not_designed_on_the_audio_thread(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """EQ-R12: with the worker running, design happens on another thread."""
        try:
            designer = MilestonePlanLoader.s_Require("M14", "src.dsp_nodes.eq", "EqDesigner")
            original = designer.s_Design
            threads: list[int] = []

            def spy(settings: Any, sample_rate: int) -> Any:
                """Record the calling thread."""
                try:
                    threads.append(threading.get_ident())
                    return original(settings, sample_rate)
                except Exception:
                    raise
                finally:
                    pass

            node = EqProbe.c_Configured(list(EqProbe.BANDS_10), [0.0] * 10)
            monkeypatch.setattr(designer, "s_Design", staticmethod(spy))
            tone = self.c_Sine()[: EqProbe.BLOCK]
            assert node.m_start_async_worker().m_is_ok()
            try:
                EqProbe.c_Run(node, tone)
                assert node.m_apply_parameter_batch({"gains": [12.0] * 10}).m_is_ok()
                deadline = time.monotonic() + 2.0
                level = 0.0
                while time.monotonic() < deadline and level < 0.2:
                    level = float(np.max(np.abs(EqProbe.c_Run(node, tone))))
                    time.sleep(0.001)
                assert level >= 0.2
                assert threads and threading.get_ident() not in threads
            finally:
                node.m_stop_async_worker()
        except Exception:
            raise
        finally:
            pass

    def test_r12_adds_no_latency(self) -> None:
        """EQ-R12: a boost answers on the first sample; no warm-up after bypass."""
        try:
            node = EqProbe.c_Configured(list(EqProbe.BANDS_10), [6.0] * 10)
            impulse = np.zeros(EqProbe.BLOCK, dtype=np.float32)
            impulse[0] = 1.0
            out = EqProbe.c_Run(node, impulse)
            assert int(np.argmax(np.abs(out))) == 0 and out[0] > 0.5
            assert node.m_prepare_resume() == 0
        except Exception:
            raise
        finally:
            pass
