"""DIP/ISP protocol resolving validated WAV paths without importing controllers."""

from pathlib import Path
from typing import Protocol

from src.diagnostics import LoggedFailure, RuntimeEventCategory
from src.dsp_core import ServiceResult


class IRecordingFileResolver(Protocol):
    """DIP/ISP protocol resolving validated WAV paths without importing controllers."""

    def m_resolve_audio_file(self, rec_id: str, track_name: str) -> ServiceResult[Path]:
        """Resolve validated WAV path for a recording track."""
        try:
            _ = (rec_id, track_name)
            return ServiceResult.s_Err("Not implemented")
        except Exception as exc:
            return LoggedFailure.s_Unexpected(exc, RuntimeEventCategory.RECORDING)
        finally:
            pass
