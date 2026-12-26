"""FP1-T-05: the training programs rest so that the graphics card keeps room for others."""

import math
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from tools.vad_training.gpu_governor import GpuGovernor
from tools.vad_training.gpu_priority import GpuPriority

MODULE: str = "tools.vad_training.gpu_governor.gpu_governor"
GIGABYTE: float = 1024.0**3


class TestGpuGovernor:
    """A faked NVML reader stands in for the card; no rest is really slept."""

    @staticmethod
    def c_Card(monkeypatch: pytest.MonkeyPatch, card: tuple[Any, ...] = ("fake",)) -> dict:
        """Fake a card with a settable load, a clock and a record of the rests."""
        try:
            state = {"load": 0.0, "used": 6.0 * GIGABYTE, "now": 0.0, "slept": []}

            def tick() -> float:
                """Return a time one second after the last one."""
                try:
                    state["now"] += 1.0
                    return state["now"]
                except Exception:
                    raise
                finally:
                    pass

            monkeypatch.setattr(f"{MODULE}.Governor_Open", lambda: card)
            monkeypatch.setattr(
                f"{MODULE}.Governor_Read",
                lambda _: (state["load"], state["used"], 10.0 * GIGABYTE),
            )
            monkeypatch.setattr(f"{MODULE}.time.monotonic", tick)
            monkeypatch.setattr(f"{MODULE}.time.sleep", state["slept"].append)
            return state
        except Exception:
            raise
        finally:
            pass

    def test_rest_follows_the_total_load(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Above the limit the rests grow, below it they shrink, within their bounds."""
        try:
            state = self.c_Card(monkeypatch)
            governor = GpuGovernor()
            state["load"] = 1.0
            busy = [governor.m_rest(0.1) for _ in range(4)]
            assert busy == sorted(busy) and busy[-1] > busy[0] > 0.1
            assert state["slept"] == busy
            state["load"] = 0.2
            idle = [governor.m_rest(0.1) for _ in range(3)]
            assert idle == sorted(idle, reverse=True) and idle[-1] < busy[-1]
            state["load"] = 1.0
            for _ in range(20):
                longest = governor.m_rest(10.0)
            assert longest == GpuGovernor.LONGEST
        except Exception:
            raise
        finally:
            pass

    def test_priority(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """Three trainings that each could fill the card: the favourite gets most of it."""
        try:
            state = self.c_Card(monkeypatch)
            sounds = ("speech", "singing", "noise")

            def Shares(silent: str = "") -> dict[str, float]:
                """Let all train for a while; return what part of the card each one uses."""
                governors = {sound: GpuGovernor() for sound in sounds if sound != silent}
                parts = dict.fromkeys(governors, 0.3)
                for _ in range(300):
                    for sound, governor in governors.items():
                        state["load"] = min(1.0, sum(parts.values()))
                        GpuPriority.s_Join(tmp_path, sound)
                        parts[sound] = 0.1 / (0.1 + governor.m_rest(0.1))
                return parts

            alike = Shares()
            assert max(alike.values()) - min(alike.values()) < 0.05
            window = GpuPriority(tmp_path)
            assert window.m_toggle("singing") == "singing" == window.m_get()
            shares = Shares()
            assert shares["singing"] > 3.0 * max(shares["speech"], shares["noise"])
            assert min(shares.values()) > 0.05, "the others go on"
            assert sum(shares.values()) < GpuGovernor.LIMIT + 0.05, "the limit holds"
            assert window.m_toggle("singing") == ""
            assert window.m_set_shares(
                {"speech": 50.0, "whisper": 0.0, "singing": 25.0, "noise": 25.0})
            by_share = Shares()
            assert by_share["speech"] > 1.3 * by_share["singing"], "it has more"
            assert min(by_share.values()) > 0.05, "the others go on"
            order = sorted(((name, turn) for name in ("noise", "speech", "whisper")
                            for turn in (1, 2, 3)), key=lambda one: window.m_order(*one))
            assert order[0] == ("speech", 1)
            assert order.index(("speech", 2)) < order.index(("noise", 2)), "twice as many rounds"
            assert order[-3:] == [("whisper", turn) for turn in (1, 2, 3)]
            with pytest.raises(ValueError):
                window.m_set_shares({"speech": 100.0})
            assert window.m_set_shares(GpuPriority.EQUAL)
            assert window.m_toggle("singing") == "singing"
            monkeypatch.setattr(GpuPriority, "FRESH", -1.0)
            assert Shares("singing")["speech"] > 0.3, "it does not train: nobody steps back"
            assert window.m_toggle("singing") == "" == window.m_get()
        except Exception:
            raise
        finally:
            GpuPriority.s_Join(tmp_path, "")

    def test_no_card_never_waits(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Without an NVIDIA card there is no load, no rest and always room."""
        try:
            state = self.c_Card(monkeypatch, ())
            governor = GpuGovernor()
            assert governor.m_rest(1.0) == 0.0 and not state["slept"]
            assert governor.m_load() == (0.0, 0.0)
            assert governor.m_has_room(1e9) and governor.m_room() == math.inf
        except Exception:
            raise
        finally:
            pass

    def test_room_under_the_limit(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """6 of 10 GB are used, so 2 GB more fit under 80 % and 3 GB do not."""
        try:
            state = self.c_Card(monkeypatch)
            state["load"] = 0.5
            governor = GpuGovernor()
            assert governor.m_load() == (0.5, 0.6)
            assert governor.m_room() == pytest.approx(2048.0)
            assert governor.m_has_room(2048.0)
            assert not governor.m_has_room(3072.0)
            assert governor.m_promise(1024.0) == 1024.0, "a program starts and will need it"
            assert governor.m_has_room(1024.0) and not governor.m_has_room(1100.0)
            state["now"] += GpuGovernor.PROMISED
            assert governor.m_has_room(2048.0), "by now it is part of what is used"
        except Exception:
            raise
        finally:
            pass

    def test_reserve_needs_cuda(self) -> None:
        """The memory of a process is only capped where there is CUDA."""
        try:
            torch = pytest.importorskip("torch")
            with pytest.MonkeyPatch.context() as patch:
                shares: list[float] = []
                patch.setattr(torch.cuda, "set_per_process_memory_fraction", shares.append)
                patch.setattr(torch.cuda, "is_available", lambda: False)
                assert not GpuGovernor.s_Reserve(torch, 0.3)
                patch.setattr(torch.cuda, "is_available", lambda: True)
                assert GpuGovernor.s_Reserve(torch, 0.3) and shares == [0.3]
        except Exception:
            raise
        finally:
            pass

    def test_evaluator_on_the_processor_never_rests(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Scoring on the processor does not use the card, so it must not wait for it."""
        try:
            pytest.importorskip("torch")
            from tools.vad_training.population_evaluator import PopulationEvaluator

            state = self.c_Card(monkeypatch)
            state["load"] = 1.0
            evaluator = PopulationEvaluator(np.zeros(16), np.ones(16), "cpu")
            assert evaluator.m_compile([])
            evaluator.m_outputs(np.zeros((1, 3, 16)))
            assert not state["slept"]
        except Exception:
            raise
        finally:
            pass
