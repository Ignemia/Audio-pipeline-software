"""Sliders that share one sum: how the others follow, locks, and when a change is reported."""

import random
from pathlib import Path
from typing import Any

import pytest

from tests.test_tools.test_specialist_studio import TestSpecialistStudio as Studio
from tools.vad_training.specialist_studio import SpecialistStudio
from tools.vad_training.split_sliders import SplitSliders
from tools.vad_training.split_sliders.utils import Split_Fit, Split_Move
from tools.vad_training.training_settings import TrainingSettings


class TestSplitSliders:
    """The sum never changes, whatever is moved."""

    NAMES: tuple[str, ...] = ("a", "b", "c", "d")

    def test_the_others_follow(self) -> None:
        """They keep their ratio; locked ones and limits stay."""
        try:
            limits = dict.fromkeys(self.NAMES, (0.0, 100.0))
            values = {"a": 40.0, "b": 30.0, "c": 20.0, "d": 10.0}
            assert Split_Move(values, "a", 70.0, set(), 1.0, limits) == {
                "a": 70.0, "b": 15.0, "c": 10.0, "d": 5.0}
            assert Split_Move(values, "a", 70.0, {"b"}, 1.0, limits) == {
                "a": 70.0, "b": 30.0, "c": 0.0, "d": 0.0}, "only as far as there is room"
            assert Split_Move(values, "a", 10.0, {"b", "c"}, 1.0, limits)["d"] == 40.0
            assert Split_Move(values, "a", 10.0, {"b", "c", "d"}, 1.0, limits) == values
            assert Split_Move(values, "a", 10.0, {"a"}, 1.0, limits) == values
            zeros = {"a": 100.0, "b": 0.0, "c": 0.0, "d": 0.0}
            assert Split_Move(zeros, "a", 40.0, set(), 1.0, limits)["c"] == 20.0
            assert Split_Fit(dict.fromkeys(self.NAMES, 0.0), 100.0, limits)["d"] == 25.0
            narrow = {**limits, "b": (10.0, 90.0)}
            assert Split_Move(values, "a", 100.0, set(), 1.0, narrow) == {
                "a": 90.0, "b": 10.0, "c": 0.0, "d": 0.0}
        except Exception:
            raise
        finally:
            pass

    def test_the_sum_stays(self) -> None:
        """Many random moves with random locks and limits."""
        try:
            dice = random.Random(5)
            for _ in range(500):
                limits = {name: (dice.choice([0.0, 5.0]), dice.choice([60.0, 100.0]))
                          for name in self.NAMES}
                values = {"a": 25.0, "b": 25.0, "c": 25.0, "d": 25.0}
                for _ in range(8):
                    locked = set(dice.sample(self.NAMES, dice.randint(0, 3)))
                    before, name = values, dice.choice(self.NAMES)
                    values = Split_Move(values, name, dice.uniform(-20, 120), locked, 1.0, limits)
                    assert sum(values.values()) == pytest.approx(100.0)
                    assert all(limits[one][0] - 1e-6 <= value <= limits[one][1] + 1e-6
                               for one, value in values.items()), (before, name, locked, values)
                    assert all(values[one] == before[one] for one in locked)
        except Exception:
            raise
        finally:
            pass

    def test_in_the_window(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """Reported once at the end; going back restores; a refused change is put back."""
        try:
            runs = Studio.c_Runs(tmp_path)

            def Visit(_: Any, page: Any) -> None:
                """Move the children of HYBRID, then sliders of its own."""
                assert not page.m_split_card.winfo_manager() and page.m_method("HYBRID")
                assert page.m_split_card.winfo_manager()
                assert "simpler" not in page.m_methods.m_fields
                assert page.m_children.m_slide("same", 40.0) and page.m_children.m_release()
                said: list[dict[str, float]] = []
                refuse = [""]

                def Take(values: dict[str, float]) -> str:
                    """Note what is reported."""
                    said.append(values)
                    return refuse[0]

                parts = tuple((name, name, "#ffffff", 0.0, 100.0) for name in self.NAMES)
                split = SplitSliders(page.m_frame, parts, 100.0, 1.0, Take)
                first = {"a": 40.0, "b": 30.0, "c": 20.0, "d": 10.0}
                assert split.m_show({name: 2.0 * value for name, value in first.items()})
                assert split.m_values == first, "scaled to the sum"
                assert split.m_slide("a", 100.0) and split.m_slide("a", 40.0)
                assert split.m_values == first and not split.m_release() and not said
                assert split.m_slide("a", 70.0) and not split.m_show(first), "it is held"
                assert split.m_release() and len(said) == 1 and said[0]["b"] == 15.0
                refuse[0] = "no"
                assert split.m_slide("a", 40.0) and not split.m_release()
                assert split.m_values == said[0] and split.m_problem.cget("text") == "no"
                for name in ("b", "c", "d"):
                    assert split.m_lock(name)
                assert split.m_sliders["b"].cget("state") == "disabled"
                assert split.m_slide("a", 10.0) and not split.m_release()
                assert split.m_problem.cget("text") == SplitSliders.STUCK
                assert not split.m_lock("b"), "open again"
                assert split.m_show({"a": 50.0, "b": 50.0}, True) and not split.m_locked
                assert not split.m_cells["c"].winfo_manager()

            Studio().m_visit(runs, monkeypatch, Visit, SpecialistStudio.GENERAL)
            plan = TrainingSettings.s_Load(runs / "specialists", "hybrid")
            assert plan.m_get("simpler") + plan.m_get("larger") == 60.0
            assert plan.m_get("simpler") == 48.0
        except Exception:
            raise
        finally:
            pass
