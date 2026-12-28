"""Traits that the user has named; they stay when a round ends or a sound starts over."""

import time
from pathlib import Path
from typing import Any

from tools.app_log import AppLog
from tools.vad_training.step_folder import StepFolder
from tools.vad_training.trait import Trait


class TraitLibrary:
    """Lives in <runs>/specialists/trait_library.json. An entry belongs to a structure and to how
    far its inputs look back, because these say what an input hears.
    """

    FILE: str = "trait_library.json"
    ENTRIES: str = "traits"
    NAME_MOST: int = 40

    def __init__(self, root: Path) -> None:
        """Bind the specialists' folder; nothing is written before something is saved."""
        try:
            self.m_root: Path = Path(root)  # the specialists' folder
            self.__m_path: Path = Path(root) / self.FILE
        except TypeError as exc:
            raise RuntimeError("Failed to initialize TraitLibrary") from exc
        finally:
            pass

    @staticmethod
    def s_Id(trait: Trait, times: tuple[float, ...]) -> str:
        """Return what tells an entry from all others."""
        try:
            return f"{trait.m_key()} | {' '.join(f'{time:g}' for time in times)}"
        except Exception:
            raise
        finally:
            pass

    def m_all(self) -> list[dict[str, Any]]:
        """Return every entry, the newest first: id, name, sound, round, times, saved, trait."""
        try:
            found = []
            for raw in (StepFolder.s_Json(self.__m_path) or {}).get(self.ENTRIES, []):
                try:
                    trait = Trait.s_FromDict(raw["trait"])
                    times = tuple(float(one) for one in raw.get("times", ()))
                    found.append({
                        "id": self.s_Id(trait, times), "name": str(raw["name"]),
                        "sound": str(raw.get("sound", "")), "round": str(raw.get("round", "")),
                        "times": times, "saved": float(raw.get("saved", 0.0)), "trait": trait})
                except (KeyError, TypeError, ValueError) as exc:
                    AppLog.s_Expected(exc, None)
                    continue  # one damaged entry must not hide the others
            return sorted(found, key=lambda one: -one["saved"])
        except (AttributeError, TypeError) as exc:
            return AppLog.s_Expected(exc, [])
        finally:
            pass

    def m_names(self) -> dict[str, str]:
        """Return the names by id."""
        try:
            return {entry["id"]: entry["name"] for entry in self.m_all()}
        except Exception:
            raise
        finally:
            pass

    def __m_store(self, entries: list[dict[str, Any]]) -> bool:
        """Write all entries."""
        try:
            return StepFolder.s_Store(self.__m_path, {self.ENTRIES: [
                {**{name: entry[name] for name in ("name", "sound", "round", "saved")},
                 "times": list(entry["times"]), "trait": entry["trait"].m_to_dict()}
                for entry in entries]}).is_file()
        except OSError:
            raise
        finally:
            pass

    def m_save(
        self, name: str, trait: Trait, times: tuple[float, ...], sound: str, place: str
    ) -> bool:
        """Keep a trait under a name, or give a kept one another name; ValueError says why not."""
        try:
            name = name.strip()
            if not 1 <= len(name) <= self.NAME_MOST:
                raise ValueError(f"A name has 1 to {self.NAME_MOST} characters.")
            known, own = self.m_all(), self.s_Id(trait, times)
            if any(entry["name"].casefold() == name.casefold() and entry["id"] != own
                   for entry in known):
                raise ValueError(f"'{name}' is the name of another trait.")
            entry = {"id": own, "name": name, "sound": sound, "round": place, "times": times,
                     "saved": time.time(), "trait": trait}
            return self.__m_store([entry, *(one for one in known if one["id"] != own)])
        except (ValueError, OSError):
            raise
        finally:
            pass

    def m_remove(self, own: str) -> bool:
        """Forget an entry; False when there is none."""
        try:
            known = self.m_all()
            left = [one for one in known if one["id"] != own]
            return len(left) < len(known) and self.__m_store(left)
        except OSError:
            raise
        finally:
            pass
