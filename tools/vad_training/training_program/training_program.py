"""A table of stages: which network trains when, how, for how long, and until when."""

from typing import Any

from tools.app_log import AppLog
from tools.vad_training.enums import TrainingMethod
from tools.vad_training.program_step import ProgramStep
from tools.vad_training.sound_plan import SoundPlan
from tools.vad_training.specialist_readout import SpecialistReadout
from tools.vad_training.specialist_rule import SpecialistRule
from tools.vad_training.step_goals import StepGoals


class TrainingProgram:
    """A row is a stage, a column one of the four sounds or what they become; cells may be empty.

    In a stage every network trains round after round until it reaches its own goals; the next
    stage begins when all of them have. The sounds come first, by their order, then joining, then
    making the result smaller.
    """

    SOUNDS: tuple[str, ...] = ("speech", "whisper", "singing", "noise")
    JOINED: str = "joined"
    SMALL: str = "small"
    COLUMNS: tuple[str, ...] = (*SOUNDS, JOINED, SMALL)
    TITLES: tuple[str, ...] = ("Speech", "Whisper", "Singing", "Noise", "Joined", "Smaller")
    METHODS: dict[str, tuple[TrainingMethod, ...]] = {
        **dict.fromkeys(SOUNDS, (TrainingMethod.NEAT, TrainingMethod.HYBRID, TrainingMethod.GRU)),
        JOINED: (TrainingMethod.GRU, TrainingMethod.JOIN),
        SMALL: (TrainingMethod.HYBRID,),
    }
    STAGES_MOST: int = 50
    # where the inputs held most for each sound (docs/plans/fp1_round_designer_plan.md)
    LOOKBACK: tuple[float, ...] = (400.0, 1200.0, 800.0, 200.0)

    def __init__(self, name: str = "") -> None:
        """Start with no stages and the standard values of every sound."""
        try:
            self.m_name: str = name
            self.m_rows: list[dict[str, ProgramStep]] = []
            self.m_sounds: dict[str, SoundPlan] = {
                sound: SoundPlan(lookback) for sound, lookback in
                zip(self.SOUNDS, self.LOOKBACK, strict=True)
            }
            half = SpecialistRule.NOISE_OWN
            noise = self.SOUNDS[-1]
            self.m_sounds[noise] = SoundPlan(self.LOOKBACK[-1], m_own=half, m_others=1.0 - half)
            self.m_sure: float = SpecialistReadout.STANDARD_SURE
        except Exception as exc:
            raise RuntimeError("Failed to initialize TrainingProgram") from exc
        finally:
            pass

    def m_add(self, steps: dict[str, ProgramStep]) -> "TrainingProgram":
        """Append a stage; returns the program."""
        try:
            for column, step in steps.items():
                if step.m_method not in self.METHODS[column]:
                    raise ValueError(f"{column} cannot be trained with {step.m_method.value}")
                asked = set(step.m_goals.m_asked()) - set(StepGoals.s_Names(column))
                asked -= set(StepGoals.LIMITS if column in self.SOUNDS else ())
                if asked:
                    raise ValueError(f"{column} has no {', '.join(sorted(asked))}")
            self.m_rows.append(dict(steps))
            return self
        except KeyError as exc:
            raise ValueError(f"there is no column {exc}") from exc
        finally:
            pass

    def m_stages(self) -> list[list[tuple[str, ProgramStep]]]:
        """Return the steps of every stage in the order of their start."""
        try:
            return [
                sorted(row.items(), key=lambda cell: (
                    cell[0] not in self.SOUNDS,
                    cell[1].m_place if cell[0] in self.SOUNDS else 0,
                    self.COLUMNS.index(cell[0]),
                )) for row in self.m_rows
            ]
        except Exception as exc:
            raise ValueError(f"the program cannot be read: {exc}") from exc
        finally:
            pass

    def m_problem(self, known: set[str] | None = None) -> str:
        """Return why the program cannot be played, or an empty text.

        known are the sounds that have a network from an earlier program.
        """
        try:
            stages, trained = self.m_stages(), set(known or ())
            if not any(stages):
                return "The program is empty: add a stage and click a + in it."
            if len(stages) > self.STAGES_MOST:
                return f"{len(stages)} stages are too many: at most {self.STAGES_MOST}."
            joined = False
            for number, steps in enumerate(stages, 1):
                for column, step in steps:
                    missing = [sound for sound in self.SOUNDS if sound not in trained]
                    if column == self.JOINED and missing:
                        return f"Stage {number}: joining needs a network for {', '.join(missing)}."
                    if column == self.SMALL and not joined:
                        return f"Stage {number}: 'Smaller' needs a joined network before it."
                    if column == self.JOINED and step.m_goals.m_asked() and steps[0][0] == column:
                        return (f"Stage {number}: 'Joined' gets better only when sounds train in "
                                "the same stage. Add one, or take its goal away.")
                    joined = joined or column == self.JOINED
                    trained.add(column)
            return ""
        except ValueError as exc:
            return AppLog.s_Expected(exc, str(exc))
        finally:
            pass

    def m_minutes(self, runners: int, first: int = 0) -> float:
        """Return how long the stages from the given one take at least: one round of each."""
        try:
            total = 0.0
            for steps in self.m_stages()[first:]:
                lines = [0.0] * max(1, runners)
                for column, step in steps:
                    if column in self.SOUNDS:
                        lines[lines.index(min(lines))] += step.m_time()
                total += max(lines)
                total += sum(step.m_time() for column, step in steps if column not in self.SOUNDS)
            return total
        except Exception as exc:
            raise ValueError(f"no time: {exc}") from exc
        finally:
            pass

    def m_to_dict(self) -> dict[str, Any]:
        """Return everything for a file."""
        try:
            rows = [
                {"steps": {name: step.m_to_dict() for name, step in row.items()}}
                for row in self.m_rows
            ]
            sounds = {name: plan.m_to_dict() for name, plan in self.m_sounds.items()}
            return {"name": self.m_name, "stages": rows, "sounds": sounds, "sure": self.m_sure}
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_FromDict(raw: dict[str, Any]) -> "TrainingProgram":
        """Return the program of a file; raises ValueError when it is none."""
        try:
            made = TrainingProgram(str(raw["name"]))
            for row in raw["stages"]:
                steps = {name: ProgramStep.s_FromDict(step) for name, step in row["steps"].items()}
                made.m_add(steps)
            for sound, plan in raw.get("sounds", {}).items():
                if sound in made.m_sounds:
                    made.m_sounds[sound] = SoundPlan.s_FromDict(plan)
            made.m_sure = float(raw.get("sure", made.m_sure))
            SpecialistReadout.s_Level(made.m_sure)
            return made
        except (KeyError, TypeError, AttributeError) as exc:
            raise ValueError(f"not a program: {exc}") from exc
        finally:
            pass
