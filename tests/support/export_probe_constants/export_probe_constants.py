"""Fixed clock and expected literals for settings export tests."""

from datetime import datetime, timezone


class ExportProbeConstants:
    """Fixed clock and expected literals for filename assertions."""

    FIXED_INSTANT: datetime = datetime(2026, 12, 4, 9, 12, 44, tzinfo=timezone.utc)
    EXPECTED_FILENAME: str = "simplyvoice-settings-v9-20261204.json"
    FILENAME_PATTERN: str = r"^simplyvoice-settings-v9-\d{8}\.json$"
    MISSING_PATH_STATUS: int = 404
    EXPECTED_SECTIONS: tuple[str, ...] = ("global", "nodes", "edges", "positions", "eq_presets")
    RAW_SUFFIX: str = " ../live/setup! preset "  # longer than the suffix cap
    EXPECTED_SUFFIXED_FILENAME: str = "simplyvoice-settings-v9-20261204-..-live-setu.json"
