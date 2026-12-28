"""The traits that a runner keeps from round to round."""

from pathlib import Path
from typing import Any

from tools.app_log import AppLog
from tools.vad_training.step_folder import StepFolder
from tools.vad_training.trait import Trait


class TraitStore:
    """One file for every sound, <runs>/specialists/traits/<sound>.json; a training that is not
    a part of a round keeps its own. A trait belongs to how far its inputs look back, because
    that says what an input hears: those of another lookback stay in the file untouched.
    """

    FOLDER: str = "traits"  # in the specialists' folder
    ALONE: str = "runner_traits.json"  # in a training without a round
    ENTRIES: str = "traits"

    def __init__(self, folder: Path, times: tuple[float, ...]) -> None:
        """Bind the store of the runner that trains in a folder."""
        try:
            self.m_path: Path = TraitStore.s_Path(folder)
            self.__m_times: list[float] = [float(time) for time in times]
        except TypeError as exc:
            raise RuntimeError("Failed to initialize TraitStore") from exc
        finally:
            pass

    @staticmethod
    def s_Path(folder: Path) -> Path:
        """Return the file of the runner that trains in a folder, or in a part of it."""
        try:
            for place in (Path(folder), Path(folder).parent):
                try:
                    home = StepFolder(place)
                except ValueError:
                    continue  # not a training of a round
                return home.m_root / TraitStore.FOLDER / f"{home.m_column}.json"
            return Path(folder) / TraitStore.ALONE
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_File(root: Path, column: str) -> Path:
        """Return the file of a sound in the specialists' folder."""
        try:
            return Path(root) / TraitStore.FOLDER / f"{column}.json"
        except TypeError as exc:
            raise ValueError(f"no such folder: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_All(path: Path) -> list[tuple[Trait, tuple[float, ...]]]:
        """Return every trait of a file with its lookback, for the window."""
        try:
            found = []
            raw = StepFolder.s_Json(Path(path)) or {}
            for one in raw.get(TraitStore.ENTRIES, []):
                try:
                    times = tuple(float(time) for time in one.get("times", ()))
                    found.append((Trait.s_FromDict(one), times))
                except (AttributeError, TypeError, ValueError):
                    continue
            return found
        except (AttributeError, TypeError, OSError):
            return []
        finally:
            pass

    def __m_entries(self) -> list[dict[str, Any]]:
        """Return all stored entries."""
        try:
            raw = StepFolder.s_Json(self.m_path) or {}
            return [one for one in raw.get(self.ENTRIES, []) if isinstance(one, dict)]
        except (AttributeError, TypeError):
            return []
        finally:
            pass

    def m_load(self) -> list[Trait]:
        """Return the traits for this lookback; a damaged one is left out."""
        try:
            found = []
            for raw in self.__m_entries():
                if raw.get("times") != self.__m_times:
                    continue
                try:
                    found.append(Trait.s_FromDict(raw))
                except ValueError:
                    continue
            return found
        except Exception:
            raise
        finally:
            pass

    def m_save(self, traits: list[Trait]) -> bool:
        """Write the traits for this lookback; those of others stay."""
        try:
            others = [one for one in self.__m_entries() if one.get("times") != self.__m_times]
            made = [{**one.m_to_dict(), "times": self.__m_times} for one in traits]
            if not others and not made and not self.m_path.is_file():
                return False
            self.m_path.parent.mkdir(parents=True, exist_ok=True)
            return StepFolder.s_Store(self.m_path, {self.ENTRIES: [*made, *others]}).is_file()
        except OSError as exc:
            AppLog.s_Failed(exc, "the runner's traits were not stored")
            return False
        finally:
            pass
