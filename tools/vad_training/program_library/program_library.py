"""The training programs that can be picked: those that come with it and the user's own."""

import json
from pathlib import Path

from tools.vad_training.enums import TrainingMethod as M
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.program_step import ProgramStep
from tools.vad_training.training_program import TrainingProgram


class ProgramLibrary:
    """One file per saved program. A saved one replaces a standard one of the same name."""

    FOLDER: str = "programs"
    STANDARD: str = "NEAT, then HYBRID, then GRU"
    HYBRID_ONLY: str = "HYBRID only"
    SHORT: str = "Short test"
    TRAIN_MINUTES: float = 20.0
    WHOLE_MINUTES: float = 30.0  # for the joined and for the smaller network
    SHORT_MINUTES: float = 1.0
    NAME_MOST: int = 60

    def __init__(self, root: Path) -> None:
        """Bind the specialists' folder; nothing is written before something is saved."""
        try:
            self.__m_folder: Path = Path(root) / self.FOLDER
        except Exception as exc:
            raise RuntimeError("Failed to initialize ProgramLibrary") from exc
        finally:
            pass

    @staticmethod
    def s_Standard(name: str) -> TrainingProgram:
        """Return a program that comes with it."""
        try:
            library, sounds = ProgramLibrary, TrainingProgram.SOUNDS
            short = name == library.SHORT
            train = library.SHORT_MINUTES if short else library.TRAIN_MINUTES
            whole = library.SHORT_MINUTES if short else library.WHOLE_MINUTES

            def Row(method: M) -> dict[str, ProgramStep]:
                """All four sounds with the same method."""
                return {sound: ProgramStep(method, train) for sound in sounds}

            made = TrainingProgram(name)
            if name == library.HYBRID_ONLY:
                made.m_add(Row(M.HYBRID), 3)
                made.m_add({TrainingProgram.JOINED: ProgramStep(M.JOIN),
                            TrainingProgram.SMALL: ProgramStep(M.HYBRID, whole)})
                return made
            if name not in (library.STANDARD, library.SHORT):
                raise ValueError(f"there is no program '{name}'")
            made.m_add(Row(M.NEAT)).m_add(Row(M.HYBRID), 1 if short else 2)
            return made.m_add({
                **Row(M.GRU), TrainingProgram.JOINED: ProgramStep(M.GRU, whole),
                TrainingProgram.SMALL: ProgramStep(M.HYBRID, whole),
            })
        except Exception:
            raise
        finally:
            pass

    def m_names(self) -> list[str]:
        """Return the names of all programs, the standard ones first."""
        try:
            names = [self.STANDARD, self.HYBRID_ONLY, self.SHORT]
            for path in sorted(self.__m_folder.glob("*.json")):
                try:
                    names.append(str(json.loads(path.read_text(encoding="utf-8"))["name"]))
                except (OSError, ValueError, KeyError, TypeError):
                    continue  # not a program: the others can still be picked
            return list(dict.fromkeys(names))
        except OSError:
            return [self.STANDARD, self.HYBRID_ONLY, self.SHORT]
        finally:
            pass

    def __m_path(self, name: str) -> Path:
        """Return the file of a program; names that differ get files that differ."""
        try:
            plain = "".join(sign if sign.isalnum() else f"_{ord(sign):x}_" for sign in name)
            return self.__m_folder / f"{plain}.json"
        except Exception:
            raise
        finally:
            pass

    def m_load(self, name: str) -> TrainingProgram:
        """Return a program; raises ValueError when there is none or it is damaged."""
        try:
            path = self.__m_path(name)
            if path.is_file():
                raw = json.loads(path.read_text(encoding="utf-8"))
                return TrainingProgram.s_FromDict(raw)
            return self.s_Standard(name)
        except OSError as exc:
            raise ValueError(f"the program cannot be read: {exc}") from exc
        finally:
            pass

    def m_save(self, program: TrainingProgram) -> Path:
        """Keep a program under its name; raises ValueError for a name that cannot be used."""
        try:
            name = program.m_name = program.m_name.strip()
            if not 0 < len(name) <= self.NAME_MOST:
                raise ValueError(f"A name needs 1 to {self.NAME_MOST} letters.")
            self.__m_folder.mkdir(parents=True, exist_ok=True)
            text = json.dumps(program.m_to_dict(), indent=1)
            return EvolutionRunFolder.s_Write(self.__m_path(name), text.encode("utf-8"))
        except ValueError:
            raise
        finally:
            pass
