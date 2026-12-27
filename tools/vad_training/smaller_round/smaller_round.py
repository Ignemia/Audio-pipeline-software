"""The round after all goals are reached: it makes the network smaller and gathers points."""

from dataclasses import replace
from typing import Any

from tools.vad_training.enums import TrainingMethod
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.goal_keeper import GoalKeeper
from tools.vad_training.program_step import ProgramStep
from tools.vad_training.step_folder import StepFolder
from tools.vad_training.step_goals import StepGoals
from tools.vad_training.training_rating import TrainingRating
from tools.vad_training.training_settings import TrainingSettings


class SmallerRound:
    """Trained as HYBRID, whatever the method of the step: only that cuts and trains again.

    Most children lose connections or neurons and none grow. It has no fixed end: whenever a
    whole round's time brought a better network it gets that time once more.
    """

    CHANGES: dict[str, float] = {"simpler": 80.0, "larger": 0.0, "grow_after": 0.0,
                                 "stall_after": 0.0}
    GAIN: float = 0.005  # share of the rating that counts as better
    FILE: str = "smaller.json"  # the rating at the last look

    def __init__(self, home: StepFolder, rule: TrainingRating, before: dict[str, Any]) -> None:
        """Bind the training; before are the facts about the network it starts from."""
        try:
            self.__m_home: StepFolder = home
            self.__m_link: EvolutionRunFolder = EvolutionRunFolder(home.m_path)
            self.m_rule: GoalKeeper = GoalKeeper(rule, home.m_planned().m_goals)
            stored = StepFolder.s_Json(home.m_path / self.FILE) or {}
            self.__m_known: float = float(stored.get("rating", self.m_rule.m_rate(before)))
        except Exception as exc:
            raise RuntimeError("Failed to initialize SmallerRound") from exc
        finally:
            pass

    @staticmethod
    def s_Step(step: ProgramStep) -> ProgramStep:
        """Return the order for this round, made from the step whose goals are reached."""
        try:
            return replace(step, m_method=TrainingMethod.HYBRID, m_fresh=False, m_smaller=True)
        except Exception:
            raise
        finally:
            pass

    def m_goes_on(self) -> bool:
        """Give the training its time once more when the last one made the network better."""
        try:
            facts = self.__m_link.m_read_status().get("facts") or {}
            rating, step = self.m_rule.m_rate(facts), self.__m_home.m_step()
            missing = self.m_rule.m_goals.m_missing(StepGoals.s_Values(facts))
            if step is None or missing or rating <= self.__m_known * (1.0 + self.GAIN):
                return False
            self.__m_known = rating
            StepFolder.s_Store(self.__m_home.m_path / self.FILE, {"rating": rating})
            plan = TrainingSettings.s_Load(self.__m_home.m_path, "hybrid")
            plan.m_change({"minutes": plan.m_get("minutes") + step.m_minutes})
            plan.m_save(self.__m_home.m_path)
            print(f"still better, {rating:.3f}: it goes on until {plan.m_get('minutes'):g} min",
                  flush=True)
            return True
        except Exception as exc:
            raise ValueError(f"the smaller round cannot go on: {exc}") from exc
        finally:
            pass
