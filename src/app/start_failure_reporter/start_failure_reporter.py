"""Says which part of the app did not start, so it is not missed without a sign."""

import sys

from src import AppMetadata
from src.app.launcher_constants import LauncherConstants
from src.diagnostics import RuntimeEventCategory, RuntimeLog


class StartFailureReporter:
    """Writes one error entry and one console line for a part that did not start."""

    @staticmethod
    def s_Check(started: bool, part: str) -> bool:
        """Return ``started``; report ``part`` when it is False."""
        try:
            if started:
                return True
            message = LauncherConstants.MSG_PART_NOT_STARTED.format(part=part)
            RuntimeLog.s_Error(message, RuntimeEventCategory.LIFECYCLE)
            print(f"[{AppMetadata.NAME}] {message}", file=sys.stderr)
            return False
        except Exception:
            return False
        finally:
            pass
