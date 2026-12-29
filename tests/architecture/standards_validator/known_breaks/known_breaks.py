"""The breaks that were in the code when a rule was added; the list may only shrink."""

import json
from collections import Counter
from pathlib import Path

from tests.architecture.standards_validator.standards_violation import StandardsViolation


class KnownBreaks:
    """Separates new violations from the ones listed in known_breaks.json.

    The file maps a message to its files and the number of times it occurs there. Never add to it:
    repair the code. An entry with a higher number than the code has must be lowered or removed.
    """

    LIST_FILE: Path = Path(__file__).with_name("known_breaks.json")

    @staticmethod
    def s_Read(list_file: Path = LIST_FILE) -> Counter[tuple[str, str]]:
        """Return how often each (file, message) pair is allowed."""
        try:
            listed = json.loads(list_file.read_text(encoding="utf-8"))
            return Counter(
                {
                    (path, message): count
                    for message, files in listed.items()
                    for path, count in files.items()
                }
            )
        except Exception as exc:
            raise RuntimeError(f"{list_file} cannot be read: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_FindProblems(
        violations: list[StandardsViolation], listed: Counter[tuple[str, str]]
    ) -> list[str]:
        """Return the errors that are not listed and the entries that no longer hold."""
        problems: list[str] = []
        try:
            errors = [one for one in violations if one.m_is_error()]
            found = Counter((one.m_path, one.m_message) for one in errors)
            problems.extend(
                one.m_format()
                for one in errors
                if found[one.m_path, one.m_message] > listed[one.m_path, one.m_message]
            )
            problems.extend(
                f"{path}: '{message}' occurs {found[path, message]} times, not {count}: "
                f"lower it in {KnownBreaks.LIST_FILE.name}"
                for (path, message), count in listed.items()
                if found[path, message] < count
            )
            return problems
        except Exception as exc:
            raise RuntimeError(f"Known breaks could not be compared: {exc}") from exc
        finally:
            pass
