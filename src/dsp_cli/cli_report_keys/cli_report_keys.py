"""Keys of the JSON report written by the offline node runner."""

from src.dsp_cli.cli_constants import CliConstants
from src.dsp_core import TelemetryKeys


class CliReportKeys:
    """Every key of the --report JSON; scripts that read the report look them up here."""

    NODE: str = "node"
    SAMPLE_RATE: str = "sample_rate"
    FRAMES: str = "frames"
    CHANNELS: str = "channels"
    INPUT: str = "input"
    OUTPUT: str = "output"
    SETTINGS: str = "settings"
    TELEMETRY: str = "telemetry"
    WARNINGS: str = "warnings"
    ENABLED: str = CliConstants.SETTINGS_ENABLED_KEY
    MODE: str = CliConstants.SETTINGS_MODE_KEY
    PARAMS: str = CliConstants.SETTINGS_PARAMS_KEY
    PEAK_DBFS: str = TelemetryKeys.PEAK_DBFS
    RMS_DBFS: str = TelemetryKeys.RMS_DBFS
