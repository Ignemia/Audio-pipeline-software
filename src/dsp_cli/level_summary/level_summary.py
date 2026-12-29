"""Peak and RMS level summary for one clip."""

from dataclasses import dataclass

from src.dsp_cli.cli_report_keys import CliReportKeys


@dataclass(frozen=True)
class LevelSummary:
    """Peak and RMS in dBFS for one clip."""

    m_peak_dbfs: float
    m_rms_dbfs: float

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
