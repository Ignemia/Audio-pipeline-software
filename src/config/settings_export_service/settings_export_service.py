"""Projects the authoritative settings document into an audio-only shareable document."""

from datetime import datetime

from src.config.default_settings_factory import DefaultSettingsFactory
from src.config.settings_export_constants import SettingsExportConstants
from src.config.settings_json_keys import SettingsJsonKeys
from src.config.settings_schema_constants import SettingsSchemaConstants
from src.config.user_settings_document import UserSettingsDocument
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
            if not isinstance(graph, dict) or not isinstance(layout, dict):
                return ServiceResult.s_Err(
                    SettingsExportConstants.MSG_MISSING_SECTION, code=StatusCode.ERROR
                )
            envelope: dict[str, object] = {
                SettingsExportConstants.DOCUMENT_KIND: (
                    SettingsExportConstants.DOCUMENT_KIND_VALUE
                ),
                SettingsJsonKeys.SCHEMA_VERSION: document.m_get_schema_version(),
                SettingsJsonKeys.APP_VERSION: document.m_get_app_version(),
                SettingsExportConstants.EXPORTED_AT_ISO: DefaultSettingsFactory.s_UtcNowIso(),
                SettingsExportConstants.SECTIONS: list(SettingsExportConstants.SECTION_NAMES),
                SettingsJsonKeys.GLOBAL: full[SettingsJsonKeys.GLOBAL],
                SettingsJsonKeys.NODES: full[SettingsJsonKeys.NODES],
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
            return ServiceResult.s_Err(
                f"{SettingsExportConstants.MSG_MISSING_SECTION}: {exc}",
                code=StatusCode.ERROR,
            )
        finally:
            pass

    def m_build_filename(self, now_utc: datetime, suffix: str = "") -> str:
        """Render the download filename from the schema version and the UTC export date."""
        try:
            stem = SettingsExportConstants.FILENAME_TEMPLATE.format(
                version=SettingsSchemaConstants.CURRENT_SCHEMA_VERSION,
                date=now_utc.strftime(SettingsExportConstants.EXPORT_DATE_FORMAT),
            )
            label = self.__m_sanitize_suffix(suffix)
            if not label:
                return stem
            return (
                stem.removesuffix(SettingsExportConstants.JSON_SUFFIX)
                + SettingsExportConstants.SLUG_SEPARATOR
                + label
                + SettingsExportConstants.JSON_SUFFIX
            )
        except Exception:
            return SettingsExportConstants.FALLBACK_FILENAME
        finally:
            pass

    def __m_sanitize_suffix(self, raw: str) -> str:
        """Reduce a caller-supplied label to a bounded filename-safe slug."""
        try:
            if not isinstance(raw, str):
                return ""
            kept = "".join(
                char if (char.isalnum() or char in SettingsExportConstants.SUFFIX_ALLOWED_CHARS)
                else SettingsExportConstants.SLUG_SEPARATOR
                for char in raw.strip()
            )
            return kept.strip(SettingsExportConstants.SLUG_SEPARATOR)[
                : SettingsExportConstants.MAX_FILENAME_SUFFIX_CHARS
            ]
        except Exception:
            return ""
        finally:
            pass

    def m_build_content_disposition(self, now_utc: datetime, suffix: str = "") -> str:
        """Render the Content-Disposition header value for the export filename."""
        try:
            return SettingsExportConstants.CONTENT_DISPOSITION_TEMPLATE.format(
                filename=self.m_build_filename(now_utc, suffix)
            )
        except Exception:
            return ""
        finally:
            pass

