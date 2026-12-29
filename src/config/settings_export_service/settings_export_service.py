"""Projects the authoritative settings document into an audio-only shareable document."""

from datetime import datetime

from src.common import UtcClock
from src.config.settings_export_constants import SettingsExportConstants
from src.config.settings_json_keys import SettingsJsonKeys
from src.config.settings_schema_constants import SettingsSchemaConstants
from src.config.user_settings_document import UserSettingsDocument
from src.diagnostics import LoggedFailure, RuntimeEventCategory
from src.dsp_core import ServiceResult, StatusCode


class SettingsExportService:
    """Projects the authoritative settings document into an audio-only shareable document."""

    def m_build_export_document(
        self, document: UserSettingsDocument
    ) -> ServiceResult[dict[str, object]]:
        """Build the stamped audio-only export document; ui and audition are never emitted."""
        try:
            full = document.m_to_dict()
            graph = full[SettingsJsonKeys.GRAPH]
            layout = full[SettingsJsonKeys.LAYOUT]
            nodes = full[SettingsJsonKeys.NODES]
            if (
                not isinstance(graph, dict)
                or not isinstance(layout, dict)
                or not isinstance(nodes, dict)
            ):
                return ServiceResult.s_Err(
                    SettingsExportConstants.MSG_MISSING_SECTION, code=StatusCode.ERROR
                )
            envelope: dict[str, object] = {
                SettingsExportConstants.DOCUMENT_KIND: (
                    SettingsExportConstants.DOCUMENT_KIND_VALUE
                ),
                SettingsJsonKeys.SCHEMA_VERSION: document.m_get_schema_version(),
                SettingsJsonKeys.APP_VERSION: document.m_get_app_version(),
                SettingsExportConstants.EXPORTED_AT_ISO: UtcClock.s_NowIso(),
                SettingsExportConstants.SECTIONS: list(SettingsExportConstants.SECTION_NAMES),
                SettingsJsonKeys.GLOBAL: {
                    key: value
                    for key, value in document.m_get_global_settings().m_to_dict().items()
                    if key not in SettingsExportConstants.LOCAL_GLOBAL_FIELDS
                },
                SettingsJsonKeys.NODES: self.c_DropLocalParams(nodes),
                SettingsJsonKeys.GRAPH: {
                    key: graph[key]
                    for key in (SettingsJsonKeys.ACTIVE_NODES, SettingsJsonKeys.EDGES)
                },
                SettingsJsonKeys.LAYOUT: {
                    SettingsJsonKeys.NODE_POSITIONS: layout[SettingsJsonKeys.NODE_POSITIONS]
                },
                SettingsJsonKeys.EQ_PRESETS: full[SettingsJsonKeys.EQ_PRESETS],
            }
            return ServiceResult.s_Ok(envelope, SettingsExportConstants.MSG_EXPORT_OK)
        except Exception as exc:
            return LoggedFailure.s_Unexpected(
                exc, RuntimeEventCategory.SETTINGS, SettingsExportConstants.MSG_MISSING_SECTION
            )
        finally:
            pass

    @staticmethod
    def c_DropLocalParams(nodes: dict[str, object]) -> dict[str, object]:
        """Return the nodes without the parameters that mean nothing on another computer."""
        try:
            shared = dict(nodes)
            for node_id, local_keys in SettingsExportConstants.LOCAL_PARAMS.items():
                entry = shared.get(node_id)
                params = entry.get(SettingsJsonKeys.PARAMS) if isinstance(entry, dict) else None
                if not isinstance(entry, dict) or not isinstance(params, dict):
                    continue
                kept = {key: value for key, value in params.items() if key not in local_keys}
                shared[node_id] = {**entry, SettingsJsonKeys.PARAMS: kept}
            return shared
        except Exception as exc:
            raise RuntimeError(f"Leaving out local parameters failed: {exc}") from exc
        finally:
            pass

    def m_build_filename(self, now_utc: datetime) -> str:
        """Render the download filename from the schema version and the UTC export date."""
        try:
            return SettingsExportConstants.FILENAME_TEMPLATE.format(
                version=SettingsSchemaConstants.CURRENT_SCHEMA_VERSION,
                date=now_utc.strftime(SettingsExportConstants.EXPORT_DATE_FORMAT),
            )
        except Exception:
            return SettingsExportConstants.FALLBACK_FILENAME
        finally:
            pass
