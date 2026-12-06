"""Stateless helpers for TolerantSettingsLoader version and skipped content handling."""

from src.config.enums import ImportAction
from src.config.import_report_paths import ImportReportPaths
from src.config.numeric_clamp_helper import NumericClampHelper
from src.config.report_value_formatter import ReportValueFormatter
from src.config.settings_import_constants import SettingsImportConstants
from src.config.settings_import_report import SettingsImportReport
from src.config.settings_json_keys import SettingsJsonKeys
from src.config.settings_schema_constants import SettingsSchemaConstants
from src.config.settings_schema_migrator import SettingsSchemaMigrator


def Config_Resolve_Version(
    raw: dict[str, object],
    report: SettingsImportReport,
) -> dict[str, object] | None:
    """Gate on schema_version and reuse the migrator for older files."""
    try:
        key = SettingsJsonKeys.SCHEMA_VERSION
        raw_version = raw.get(key)
        if raw_version is None:
            report.m_add_note(SettingsImportConstants.MSG_VERSION_ABSENT)
            return raw
        parsed = NumericClampHelper.s_ParseInt(raw_version)
        if parsed is None or parsed < SettingsSchemaConstants.MIN_SCHEMA_VERSION:
            report.m_add_note(SettingsImportConstants.MSG_VERSION_UNPARSABLE)
            return raw
        if parsed > SettingsSchemaConstants.CURRENT_SCHEMA_VERSION:
            report.m_record(
                key,
                ImportAction.REJECTED,
                parsed,
                None,
                SettingsImportConstants.MSG_VERSION_FUTURE,
            )
            return None
        if parsed < SettingsSchemaConstants.CURRENT_SCHEMA_VERSION:
            mig_res = SettingsSchemaMigrator.s_Migrate(raw)
            migrated = mig_res.m_get_data()
            if mig_res.m_is_err() or not isinstance(migrated, dict):
                report.m_record(
                    key,
                    ImportAction.SKIPPED,
                    parsed,
                    None,
                    f"{mig_res.m_get_message()}; merged at the current version instead",
                )
                return raw
            report.m_add_note(
                SettingsImportConstants.MSG_MIGRATED.format(
                    version=parsed,
                    current=SettingsSchemaConstants.CURRENT_SCHEMA_VERSION,
                )
            )
            return migrated
        return raw
    except Exception:
        return None
    finally:
        pass


def Config_Record_Skipped_Content(
    work: dict[str, object],
    report: SettingsImportReport,
) -> bool:
    """Report out-of-scope content: window state, monitor routing, envelope stamps."""
    try:
        if SettingsJsonKeys.UI in work:
            report.m_record(
                ImportReportPaths.UI,
                ImportAction.SKIPPED,
                ReportValueFormatter.s_DescribeShape(work.get(SettingsJsonKeys.UI)),
                None,
                SettingsImportConstants.MSG_SKIPPED_UI_SECTION,
            )
        raw_graph = work.get(SettingsJsonKeys.GRAPH)
        if isinstance(raw_graph, dict) and SettingsJsonKeys.AUDITION in raw_graph:
            report.m_record(
                ImportReportPaths.AUDITION,
                ImportAction.SKIPPED,
                ReportValueFormatter.s_DescribeShape(raw_graph.get(SettingsJsonKeys.AUDITION)),
                None,
                SettingsImportConstants.MSG_SKIPPED_AUDITION,
            )
        for key in work:
            if key in SettingsImportConstants.KNOWN_ROOT_KEYS:
                continue
            reason = (
                SettingsImportConstants.MSG_SKIPPED_METADATA
                if key in SettingsImportConstants.ENVELOPE_KEYS
                else SettingsImportConstants.MSG_UNKNOWN_KEY
            )
            report.m_record(
                key,
                ImportAction.SKIPPED,
                ReportValueFormatter.s_DescribeShape(work.get(key)),
                None,
                reason,
            )
        return True
    except Exception:
        return False
    finally:
        pass
