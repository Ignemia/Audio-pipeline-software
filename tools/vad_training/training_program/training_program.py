"""A table of rounds: which network trains when, how and for how long."""

from typing import Any

from tools.vad_training.enums import TrainingMethod
from tools.vad_training.program_step import ProgramStep
from tools.vad_training.sound_plan import SoundPlan
from tools.vad_training.specialist_readout import SpecialistReadout
from tools.vad_training.specialist_rule import SpecialistRule


class TrainingProgram:
    """A row is a round, a column one of the four sounds or what they become; cells may be empty.

    A round begins when the one before is complete. In it the sounds come first, by their order,
    then joining, then making the result smaller.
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
    ROUNDS_MOST: int = 50
    # where the inputs held most for each sound (docs/plans/fp1_round_designer_plan.md)
    LOOKBACK: tuple[float, ...] = (400.0, 1200.0, 800.0, 200.0)

    def __init__(self, name: str = "") -> None:
        """Start with no rounds and the standard values of every sound."""
        try:
            self.m_name: str = name
            self.m_rows: list[dict[str, ProgramStep]] = []
            self.m_repeats: list[int] = []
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

    def m_add(self, steps: dict[str, ProgramStep], repeat: int = 1) -> "TrainingProgram":
        """Append a round; returns the program."""
        try:
            for column, step in steps.items():
                if step.m_method not in self.METHODS[column]:
                    raise ValueError(f"{column} cannot be trained with {step.m_method.value}")
            self.m_rows.append(dict(steps))
            self.m_repeats.append(max(1, int(repeat)))
            return self
        except KeyError as exc:
            raise ValueError(f"there is no column {exc}") from exc
        finally:
            pass

    def m_rounds(self) -> list[list[tuple[str, ProgramStep]]]:
        """Return every round that is played, each with its steps in the order of their start."""
        try:
            rounds = []
            for row, repeat in zip(self.m_rows, self.m_repeats, strict=True):
                steps = sorted(row.items(), key=lambda cell: (
                    cell[0] not in self.SOUNDS, self.COLUMNS.index(cell[0]) if
                    cell[0] not in self.SOUNDS else cell[1].m_place, self.COLUMNS.index(cell[0])
                ))
                rounds += [steps] * repeat
            return rounds
        except Exception as exc:
            raise ValueError(f"the program cannot be read: {exc}") from exc
        finally:
            pass

    def m_places(self) -> list[int]:
        """Return for every played round the row it comes from."""
        try:
            return [place for place, repeat in enumerate(self.m_repeats) for _ in range(repeat)]
        except Exception:
            raise
        finally:
            pass

    def m_problem(self, known: set[str] | None = None) -> str:
        """Return why the program cannot be played, or an empty text.

        known are the sounds that have a network from an earlier program.
        """
        try:
            rounds, trained = self.m_rounds(), set(known or ())
            if not any(rounds):
                return "The program is empty: add a round and click a + in it."
            if len(rounds) > self.ROUNDS_MOST:
                return f"{len(rounds)} rounds are too many: at most {self.ROUNDS_MOST}."
            joined = False
            for number, steps in enumerate(rounds, 1):
                for column, _ in steps:
                    missing = [sound for sound in self.SOUNDS if sound not in trained]
                    if column == self.JOINED and missing:
                        return f"Round {number}: joining needs a network for {', '.join(missing)}."
                    if column == self.SMALL and not joined:
                        return f"Round {number}: 'Smaller' needs a joined network before it."
                    joined = joined or column == self.JOINED
                    trained.add(column)
            return ""
        except ValueError as exc:
            return str(exc)
        finally:
            pass

    def m_minutes(self, runners: int, first: int = 0) -> float:
        """Return about how long the rounds from the given one take with so many runners."""
        try:
            total = 0.0
            for steps in self.m_rounds()[first:]:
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
                {"repeat": repeat, "steps": {name: step.m_to_dict() for name, step in row.items()}}
                for row, repeat in zip(self.m_rows, self.m_repeats, strict=True)
            ]
            sounds = {name: plan.m_to_dict() for name, plan in self.m_sounds.items()}
            return {"name": self.m_name, "rounds": rows, "sounds": sounds, "sure": self.m_sure}
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_FromDict(raw: dict[str, Any]) -> "TrainingProgram":
        """Return the program of a file; raises ValueError when it is none."""
        try:
            made = TrainingProgram(str(raw["name"]))
            for row in raw["rounds"]:
                steps = {name: ProgramStep.s_FromDict(step) for name, step in row["steps"].items()}
                made.m_add(steps, int(row.get("repeat", 1)))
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
