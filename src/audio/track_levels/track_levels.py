"""Peak and RMS level of one recorded track."""

from dataclasses import dataclass

from src.common import JsonNumber
from src.dsp_core import DspBaseConstants


@dataclass(frozen=True)
class TrackLevels:
    """Peak and RMS level of one recorded track in dBFS."""

    m_peak_dbfs: float = DspBaseConstants.SILENCE_DBFS
    m_rms_dbfs: float = DspBaseConstants.SILENCE_DBFS

    @staticmethod
    def s_FromDict(data: dict[str, object], peak_key: str, rms_key: str) -> "TrackLevels":
        """Read both levels of one track; a missing or broken number reads as silence."""
        try:
            peak = JsonNumber.s_Float(data.get(peak_key))
            rms = JsonNumber.s_Float(data.get(rms_key))
            return TrackLevels(
                DspBaseConstants.SILENCE_DBFS if peak is None else peak,
                DspBaseConstants.SILENCE_DBFS if rms is None else rms,
            )
        except Exception:
            return TrackLevels()
        finally:
            pass

    def m_to_dict(self, peak_key: str, rms_key: str) -> dict[str, object]:
        """Serialize both levels under the keys of one track."""
        try:
            return {peak_key: round(self.m_peak_dbfs, 2), rms_key: round(self.m_rms_dbfs, 2)}
        except Exception:
            return {}
        finally:
            pass
