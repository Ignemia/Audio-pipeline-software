"""HTTP codes, probe values, and payload literals for settings transfer API tests."""

from src.config import SettingsSchemaConstants
from src.dsp_core import NodeIds


class TransferApiConstants:
    """HTTP codes, probe values, and payload literals for the transfer tests."""

    HTTP_OK: int = 200
    HTTP_BAD_REQUEST: int = 400
    HTTP_NOT_FOUND: int = 404
    HTTP_METHOD_NOT_ALLOWED: int = 405
    HTTP_SERVER_ERROR: int = 500
    FUTURE_SCHEMA_VERSION: int = SettingsSchemaConstants.CURRENT_SCHEMA_VERSION + 1
    TUNED_GATE_THRESH: float = -40.0
    OFF_RANGE_GATE_THRESH: float = -121.5
    OVERSIZE_FILLER_CHARS: int = 1_100_000
    UNKNOWN_NODE_ID: str = "phones"
    GHOST_NODE_ID: str = "ghost"
    LOCKED_NODE_ID: str = NodeIds.ANC_FILTER
    OFF_DOMAIN_BUFFER_SIZE: int = 96
    FILENAME_PREFIX: str = "resonantaudio-settings-v6-"
    GATE_PARAM_KEY: str = "thresh"
    UNKNOWN_PARAM: str = "bass"
    SETTINGS_FILENAME: str = "settings.json"
