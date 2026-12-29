"""Turns the $...$ formulas of the roadmap into plain characters for the deck."""

import re

from tools.docs_extractor.extractor_constants import ExtractorConstants

_RE_FORMULA: re.Pattern[str] = re.compile(r"\$([^$]+)\$")
_RE_FORMULA_TEXT: re.Pattern[str] = re.compile(r"\\text\{([^}]*)\}")


def Plan_Plain_Formula(formula: re.Match[str]) -> str:
    """Return one matched formula as plain characters."""
    try:
        plain = _RE_FORMULA_TEXT.sub(r"\1", formula.group(1))
        for command, symbol in ExtractorConstants.FORMULA_SYMBOLS:
            plain = plain.replace(command, symbol)
        return plain
    except Exception as exc:
        raise ValueError(f"Unreadable formula: {exc}") from exc
    finally:
        pass


def Plan_Plain_Text(text: str) -> str:
    """Return the stripped text with its formulas as plain characters; code spans stay."""
    try:
        parts = text.strip().split("`")
        for index in range(0, len(parts), 2):
            parts[index] = _RE_FORMULA.sub(Plan_Plain_Formula, parts[index])
        return "`".join(parts)
    except Exception as exc:
        raise ValueError(f"No plain text for '{text}': {exc}") from exc
    finally:
        pass
