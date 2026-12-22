"""Fixed clock and expected literals for settings export tests."""

from datetime import datetime, timezone


class ExportProbeConstants:
    """Fixed clock and expected literals for filename assertions."""

    FIXED_INSTANT: datetime = datetime(2026, 12, 4, 9, 12, 44, tzinfo=timezone.utc)
    EXPECTED_FILENAME: str = "resonantaudio-settings-v6-20261204.json"
    FILENAME_PATTERN: str = r"^resonantaudio-settings-v6-\d{8}\.json$"
    MISSING_PATH_STATUS: int = 404
