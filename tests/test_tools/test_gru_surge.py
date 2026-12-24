"""Wider GRUs while the error of the GRUs stands still."""

from types import SimpleNamespace
from typing import Any

import pytest

from tests.test_tools.test_gru_generations import Networks, TestGruGenerations
from tools.vad_training.gru_child import GruChild
from tools.vad_training.gru_recombiner import GruRecombiner
from tools.vad_training.gru_stack import GruStack
from tools.vad_training.gru_surge import GruSurge

torch = pytest.importorskip("torch")

VALUES: dict[str, float] = {
    "grow_after": 1, "grow_gain": 0.5, "grow_units": 3, "grow_waves": 3, "grow_most": 12,
    "grow_shake": 0,
}


class TestGruSurge:
    """Newcomers come after a generation without gain, are bred, and get wider."""

    def test_newcomers_while_the_error_stands(self) -> None:
        """Waves of wider GRUs, then the best of them is bred with the best; a gain ends it."""
        try:
            judge: Any = SimpleNamespace(m_error=lambda _: 0.3)
            sound = torch.randn(2, 20, 16)
            surge = GruSurge(torch, judge, sound, 1)
            front = GruChild(Networks.c_Gru(6, 3), 0.2, "GRU 1", way=GruRecombiner.KEPT)
            crosses = [GruChild(Networks.c_Gru(6, n), 0.25, f"cross {n}", ("GRU 1", "GRU 2"))
                       for n in (4, 5, 6)]
            bred = [crosses[0], front, *crosses[1:]]
            pool = [front, GruChild(front.m_values, 0.2, "GRU 2")]
            assert surge.m_next(pool, bred, VALUES.__getitem__) is bred, "the first look"
            first = surge.m_next(pool, bred, VALUES.__getitem__)
            assert first[0] is front and [c.m_way for c in first[1:]] == [GruSurge.WAY] * 3
            names = [child.m_origin.split(",")[0] for child in first[1:]]
            assert names == ["cross 4", "cross 5", "cross 6"], "built from the crosses"
            widths = [GruStack.s_Widths(child.m_values)[0] for child in first[1:]]
            assert all(9 <= width <= 12 for width in widths)
            heard = TestGruGenerations.c_Say(first[1].m_values, sound)
            was = TestGruGenerations.c_Say(crosses[0].m_values, sound)
            assert (heard - was).abs().max() < 0.2, "new units start with hardly any say"
            names = ["GRU 1", "GRU 2", "GRU 3", "GRU 4"]
            assert surge.m_note(dict(zip(names, first, strict=True)))
            pool = [GruChild(front.m_values, 0.2, "GRU 1"),
                    GruChild(first[1].m_values, 0.21, "GRU 2")]
            second = surge.m_next(pool, bred, VALUES.__getitem__)
            assert second[1].m_way == "bred"
            assert GruStack.s_Widths(second[1].m_values)[0] == (6 + widths[0] + 1) // 2
            assert [c.m_way for c in second[2:]] == [GruSurge.WAY] * 2, "crosses again"
            assert all(GruStack.s_Widths(c.m_values)[0] == 12 for c in second[2:]), "at most 12"
            better = [GruChild(front.m_values, 0.1, "GRU 1")]
            assert surge.m_next(better, bred, VALUES.__getitem__) is bred
            never = {**VALUES, "grow_after": 0}
            assert surge.m_next(better, bred, never.__getitem__) is bred
        except Exception:
            raise
        finally:
            pass

    def test_at_the_widest_weak_units_are_replaced(self) -> None:
        """A GRU that cannot widen gets fresh units in place of the ones that matter least."""
        try:
            judge: Any = SimpleNamespace(m_error=lambda _: 0.3)
            surge = GruSurge(torch, judge, torch.randn(2, 20, 16), 1)
            front = GruChild(Networks.c_Gru(12, 3), 0.2, "GRU 1", way=GruRecombiner.KEPT)
            cross = GruChild(Networks.c_Gru(12, 4), 0.25, "a cross", ("GRU 1", "GRU 2"))
            for _ in range(2):
                found = surge.m_next([front], [front, cross], VALUES.__getitem__)
            assert GruStack.s_Widths(found[1].m_values) == (12, 12)
            assert not torch.equal(
                found[1].m_values["gru"]["weight_ih_l0"], cross.m_values["gru"]["weight_ih_l0"]
            )
        except Exception:
            raise
        finally:
            pass
