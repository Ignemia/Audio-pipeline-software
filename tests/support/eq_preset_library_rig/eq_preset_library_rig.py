"""A preset library service on a real settings file in a temporary folder."""

import json
from pathlib import Path
from typing import Any

from src.api.eq_preset_report import EqPresetReport
from src.config import (
    EqPresetLibraryService,
    LocalJsonSettingsRepository,
    PipelineStateStoreService,
    SettingsDocumentEditor,
)


class EqPresetLibraryRig:
    """Store, repository and service; a second rig on the same folder is a restart."""

    def __init__(self, config_dir: Path) -> None:
        """Load (or create) the settings file in config_dir."""
        try:
            self.m_repo: LocalJsonSettingsRepository = LocalJsonSettingsRepository(
                config_dir=config_dir
            )
            self.m_store: PipelineStateStoreService = PipelineStateStoreService(
                repository=self.m_repo, debounce_sec=0.01
            )
            assert self.m_store.m_initialize().m_is_ok()
            self.m_service: EqPresetLibraryService = EqPresetLibraryService(self.m_store)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Curve(gain_db: float = 3.0) -> dict[str, object]:
        """A valid three-band curve."""
        try:
            return {
                "bandCount": 3,
                "frequencies": [100.0, 1000.0, 5000.0],
                "gains": [gain_db, 0.0, -gain_db],
                "slopes": [0.0, 0.0, 0.0],
                "slopeManual": [0, 0, 0],
                "curveType": "bezier",
            }
        except Exception:
            raise
        finally:
            pass

    def m_save(self, title: str, gain_db: float = 3.0) -> str:
        """Save a curve and return its id."""
        try:
            result = self.m_service.m_save(title, self.s_Curve(gain_db))
            assert result.m_is_ok(), result.m_get_message()
            saved = result.m_get_data()
            assert saved is not None
            return saved.m_preset_id
        except Exception:
            raise
        finally:
            pass

    def m_library(self) -> Any:
        """The listed library."""
        try:
            library = self.m_service.m_get_library().m_get_data()
            assert library is not None
            return EqPresetReport.s_Describe(library)
        except Exception:
            raise
        finally:
            pass

    def m_titles(self) -> list[str]:
        """Names of the own presets."""
        try:
            return [own["title"] for own in self.m_library()["own"]]
        except Exception:
            raise
        finally:
            pass

    def m_hidden(self) -> list[str]:
        """Ids of everything hidden, built-in first."""
        try:
            library = self.m_library()
            return [p["id"] for p in [*library["presets"], *library["own"]] if p["hidden"]]
        except Exception:
            raise
        finally:
            pass

    def m_file(self) -> Any:
        """The settings file as it is on disk."""
        try:
            return json.loads(self.m_repo.m_get_settings_path().read_text(encoding="utf-8"))
        except Exception:
            raise
        finally:
            pass

    def m_set_equalizer(self, active_preset: str) -> bool:
        """Record which preset the equalizer shows."""
        try:
            result = self.m_store.m_update_document(
                lambda document: SettingsDocumentEditor.s_ChangeNode(
                    document, "eq", params={"gains": [1.0] * 10}, active_preset=active_preset
                )
            )
            assert result.m_is_ok()
            return True
        except Exception:
            raise
        finally:
            pass

    def m_equalizer(self) -> Any:
        """The saved equalizer node."""
        try:
            return self.m_store.m_get_document_snapshot().m_get_nodes()["eq"]
        except Exception:
            raise
        finally:
            pass
