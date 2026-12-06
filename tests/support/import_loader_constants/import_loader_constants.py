"""Probe values for the tolerant settings import merge matrix."""

from src.config import SettingsSchemaConstants


class ImportLoaderConstants:
    """Probe values for the merge matrix, named so no case carries a bare literal."""

    FUTURE_SCHEMA_VERSION: int = SettingsSchemaConstants.CURRENT_SCHEMA_VERSION + 1
    LEGACY_SCHEMA_VERSION: int = SettingsSchemaConstants.SCHEMA_V2
    UNPARSABLE_SCHEMA_VERSION: str = "four"
    NEGATIVE_SCHEMA_VERSION: int = -2
    TUNED_GATE_THRESH: float = -46.5
    TUNED_COMP_THRESH: float = -25.5
    CURRENT_GATE_RELEASE: float = 200.0
    OUT_OF_RANGE_GATE_THRESH: float = -121.5
    OUT_OF_RANGE_RATIO: float = 99.0
    OUT_OF_RANGE_SAMPLE_RATE: int = 441000
    OUT_OF_RANGE_COORD_X: float = 990000.0
    OFF_DOMAIN_BUFFER_SIZE: int = 96
    OFF_DOMAIN_MODE: str = "expert"
    OFF_DOMAIN_TIER: str = "quantum"
    OFF_DOMAIN_DETECT_MODE: str = "Peakk"
    IN_DOMAIN_RELEASE_MS: float = 250.0
    UNKNOWN_NODE_ID: str = "phones"
    GHOST_NODE_ID: str = "ghost"
    UNKNOWN_PARAM: str = "bass"
    ADV_MODE_TEXT: str = "ADV"
    PEAK_MODE_TEXT: str = "peak"
    NON_FINITE_TEXT: str = "NaN"
    NOT_A_LIST: str = "not-a-list"
    NOT_AN_OBJECT: int = 7
    TRUNCATION_PROBE_LIMIT: int = 4
    TRUNCATION_PROBE_RECORDS: int = 8
