"""The setup and run scripts know the exit codes of the tools they call."""

import re
from pathlib import Path

from tools.frontend_builder import BuildOutcome
from tools.model_fetcher import ModelFetchOutcome

ROOT = Path(__file__).resolve().parents[2]

# Each script's own statement of an exit code, and the outcome it stands for.
CODE_PATTERNS = (
    ("setup.ps1", r"(?m)^\$OnlyDenoiseModelsMissing = (\d+)\b", ModelFetchOutcome.OPTIONAL_MISSING),
    ("setup.sh", r"(?m)^ONLY_DENOISE_MODELS_MISSING=(\d+)\b", ModelFetchOutcome.OPTIONAL_MISSING),
    ("setup.ps1", r"(?m)^\$BuildEndedWithOldOne = (\d+)\b", BuildOutcome.OLD_BUILD_KEPT),
    ("setup.sh", r"(?m)^BUILD_ENDED_WITH_OLD_ONE=(\d+)\b", BuildOutcome.OLD_BUILD_KEPT),
    ("run.ps1", r"(?m)^\$BuildEndedWithOldOne = (\d+)\b", BuildOutcome.OLD_BUILD_KEPT),
    ("run.sh", r"(?m)^BUILD_ENDED_WITH_OLD_ONE=(\d+)\b", BuildOutcome.OLD_BUILD_KEPT),
)


class TestScriptExitCodes:
    """A renumbered outcome would turn a warning into a stopped setup or start."""

    def test_scripts_use_the_codes_of_the_tools(self) -> None:
        """Every script names the value of the enumeration."""
        try:
            for name, pattern, outcome in CODE_PATTERNS:
                codes = re.findall(pattern, (ROOT / name).read_text(encoding="utf-8"))
                assert codes == [str(outcome.value)], f"{name}: {outcome!r}"
        except Exception:
            raise
        finally:
            pass
