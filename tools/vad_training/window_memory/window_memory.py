"""What the window remembers between two openings."""

import json
from pathlib import Path
from typing import Any

from tools.app_log import AppLog


class WindowMemory:
    """Runners, finish time, the open tab, and values that were changed but not saved yet.

    Every change is written at once, so nothing depends on closing the window properly.
    """

    FILE: str = "window.json"

    def __init__(self, root: Path) -> None:
        """Read what is stored in the runs folder."""
        try:
            self.__m_path: Path = Path(root) / self.FILE
            self.__m_values: dict[str, Any] = {}
            if self.__m_path.is_file():
                self.__m_values = dict(json.loads(self.__m_path.read_text(encoding="utf-8")))
        except (OSError, ValueError) as exc:
            AppLog.s_Expected(exc, None)
            self.__m_values = {}
        finally:
            pass

    def m_get(self, name: str, standard: Any = None) -> Any:
        """Return a remembered value."""
        try:
            return self.__m_values.get(name, standard)
        except Exception as exc:
            return AppLog.s_Handled(exc, standard)
        finally:
            pass

    def m_set(self, name: str, value: Any) -> bool:
        """Remember a value; None forgets it."""
        try:
            if self.__m_values.get(name) == value:
                return True
            if value is None:
                self.__m_values.pop(name, None)
            else:
                self.__m_values[name] = value
            partial = self.__m_path.with_suffix(".tmp")
            partial.write_text(json.dumps(self.__m_values, indent=1), encoding="utf-8")
            partial.replace(self.__m_path)
            return True
        except OSError as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass
