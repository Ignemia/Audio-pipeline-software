"""Peak and RMS level summary for one clip."""

from src.dsp_cli.cli_report_keys import CliReportKeys


class LevelSummary:
    """Peak and RMS in dBFS for one clip."""

    def __init__(self, peak_dbfs: float, rms_dbfs: float) -> None:
        """Initialize level summary in dBFS."""
        try:
            self.m_peak_dbfs: float = peak_dbfs
            self.m_rms_dbfs: float = rms_dbfs
        except Exception as exc:
            raise ValueError("Failed to initialize LevelSummary") from exc
        finally:
            pass

    def m_to_dict(self) -> dict[str, float]:
        """Serialize for the JSON report."""
        try:
            return {
                CliReportKeys.PEAK_DBFS: self.m_peak_dbfs,
                CliReportKeys.RMS_DBFS: self.m_rms_dbfs,
            }
        except Exception:
            return {}
        finally:
            pass

