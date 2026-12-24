"""The minutes of a round."""

import math
from pathlib import Path

import pytest

from tools.vad_training.evolution_run_store import EvolutionRunStore
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K
from tools.vad_training.round_clock import RoundClock
from tools.vad_training.training_settings import TrainingSettings


class TestRoundClock:
    """Typed minutes, and the minutes of a run; HYBRID 5 and NEAT 5 have no limit."""

    def test_typed_minutes(self, tmp_path: Path) -> None:
        """They are stored for all windows; impossible ones change nothing."""
        try:
            store = EvolutionRunStore(tmp_path)
            clock = RoundClock(store)
            assert clock.m_get() == RoundClock.STANDARD
            assert clock.m_set({"gru": "10"}) == {**RoundClock.STANDARD, "gru": 10.0}
            for wrong in ({"gru": 0}, {"others": "soon"}, {"others": 1e9}, {"others": math.nan}):
                with pytest.raises(ValueError):
                    clock.m_set(wrong)
            assert RoundClock(store).m_get() == {**RoundClock.STANDARD, "gru": 10.0}
            assert clock.m_set({"versions": 100, "card": 70})["versions"] == 100.0
            for wrong in ({"card": 99}, {"finalists": 0}, {"nothing": 1}):
                with pytest.raises(ValueError):
                    clock.m_set(wrong)
            (tmp_path / RoundClock.FILE).write_text("{broken")
            assert clock.m_get() == RoundClock.STANDARD
        except Exception:
            raise
        finally:
            pass

    def test_minutes_of_a_run(self, tmp_path: Path) -> None:
        """A shorter limit of the runner stays; HYBRID 5 and NEAT 5 have none."""
        try:
            clock = RoundClock(EvolutionRunStore(tmp_path))
            plan = TrainingSettings("hybrid")
            assert clock.m_limit(plan, ("hybrid", 0)) == 15.0
            plan.m_change({"minutes": 4})
            assert clock.m_limit(plan, ("hybrid", 1)) == 4.0
            long = TrainingSettings("hybrid")
            assert clock.m_limit(long, ("hybrid", 4)) == K.NO_LIMIT_MINUTES
            assert long.m_get("minutes") == K.NO_LIMIT_MINUTES
            neat = TrainingSettings("neat")
            assert clock.m_limit(neat, ("neat", 4)) == K.NO_LIMIT_MINUTES
            assert clock.m_limit(TrainingSettings("neat"), ("neat", 0)) == 15.0
        except Exception:
            raise
        finally:
            pass
