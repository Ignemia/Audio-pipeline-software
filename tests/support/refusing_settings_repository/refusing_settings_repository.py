"""Settings file on a disk that a test can fill up."""

from pathlib import Path

from src.config import (
    DefaultDocumentSource,
    LocalJsonSettingsRepository,
    SettingsSaveOutcome,
    UserSettingsDocument,
)
from src.dsp_core import ServiceResult, StatusCode


class RefusingSettingsRepository(LocalJsonSettingsRepository):
    """Works like the real one until m_is_full is set; then every save fails."""

    REFUSAL: str = "No space left on device"

    def __init__(self, config_dir: Path, defaults: DefaultDocumentSource | None = None) -> None:
        """Start with room on the disk."""
        try:
            super().__init__(config_dir=config_dir, defaults=defaults)
            self.m_is_full: bool = False
        except Exception:
            raise
        finally:
            pass

    def m_save(self, document: UserSettingsDocument) -> ServiceResult[SettingsSaveOutcome]:
        """Refuse while the disk is full, else save."""
        try:
            if self.m_is_full:
                return ServiceResult.s_Err(self.REFUSAL, code=StatusCode.ERROR)
            return super().m_save(document)
        except Exception:
            raise
        finally:
            pass
