"""Stateless helpers for TolerantSettingsLoader version and skipped content handling."""

from src.config.eq_preset_library_model import EqPresetLibraryModel
from src.config.eq_preset_section_reader import EqPresetSectionReader
from src.config.import_report_constants.enums import ImportAction
from src.config.import_report_paths import ImportReportPaths
from src.config.node_settings_model import NodeSettingsModel
from src.config.numeric_clamp_helper import NumericClampHelper
from src.config.report_value_formatter import ReportValueFormatter
from src.config.settings_import_constants import SettingsImportConstants
from src.config.settings_import_report import SettingsImportReport
from src.config.settings_json_keys import SettingsJsonKeys
from src.config.settings_schema_constants import SettingsSchemaConstants
from src.config.settings_schema_migrator import SettingsSchemaMigrator
from src.dsp_core import ServiceResult, StatusCode


def Config_Resolve_Version(
    raw: dict[str, object],
    report: SettingsImportReport,
) -> ServiceResult[dict[str, object]]:
    """Gate on schema_version and reuse the migrator; an error says why the file cannot be read."""
    try:
        key = SettingsJsonKeys.SCHEMA_VERSION
        raw_version = raw.get(key)
        if raw_version is None:
            report.m_add_note(SettingsImportConstants.MSG_VERSION_ABSENT)
            return ServiceResult.s_Ok(raw)
        parsed = NumericClampHelper.s_ParseInt(raw_version)
        if parsed is None or parsed < SettingsSchemaConstants.MIN_SCHEMA_VERSION:
            report.m_add_note(SettingsImportConstants.MSG_VERSION_UNPARSABLE)
            return ServiceResult.s_Ok(raw)
        if parsed > SettingsSchemaConstants.CURRENT_SCHEMA_VERSION:
            report.m_reject(key, parsed, SettingsImportConstants.MSG_VERSION_FUTURE)
            return ServiceResult.s_Err(
                SettingsImportConstants.MSG_VERSION_FUTURE, code=StatusCode.INVALID_PARAMETER
            )
        if parsed < SettingsSchemaConstants.CURRENT_SCHEMA_VERSION:
            mig_res = SettingsSchemaMigrator.s_Migrate(raw)
            migrated = mig_res.m_get_data()
            if mig_res.m_is_err() or not isinstance(migrated, dict):
                report.m_record(
                    key,
                    ImportAction.SKIPPED,
                    parsed,
                    None,
                    f"{mig_res.m_get_message()}; {SettingsImportConstants.MSG_MIGRATION_SKIPPED}",
                )
                return ServiceResult.s_Ok(raw)
            report.m_add_note(
                SettingsImportConstants.MSG_MIGRATED.format(
                    version=parsed,
                    current=SettingsSchemaConstants.CURRENT_SCHEMA_VERSION,
                )
            )
            return ServiceResult.s_Ok(migrated)
        return ServiceResult.s_Ok(raw)
    except Exception as exc:
        return ServiceResult.s_Err(
            f"{SettingsImportConstants.MSG_VERSION_CHECK_FAILED}: {exc}", code=StatusCode.ERROR
        )
    finally:
        pass


def Config_Put_File_Values_Last(
    node: NodeSettingsModel, entry: dict[str, object]
) -> NodeSettingsModel:
    """Return node with the parameters of the file after the kept ones, both in their old order.

    A node applies values in order, and a preset or a macro replaces the values before it.
    """
    try:
        named = entry.get(SettingsJsonKeys.PARAMS)
        if not isinstance(named, dict):
            return node
        params = node.m_get_params()
        return NodeSettingsModel(
            node_id=node.m_get_node_id(),
            enabled=node.m_is_enabled(),
            mode=node.m_get_mode(),
            active_preset=node.m_get_active_preset(),
            params=dict(sorted(params.items(), key=lambda item: item[0] in named)),
        )
    except Exception as exc:
        raise ValueError("Failed to order the parameters of an import") from exc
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


def Config_Merge_Eq_Presets(
    section: object,
    base: EqPresetLibraryModel,
    report: SettingsImportReport,
) -> EqPresetLibraryModel:
    """Add or replace own presets by id and take over the file's list of hidden ones.

    A bad entry is reported and left out; the presets already here are never deleted.
    """
    try:

        def record_refused(path: str, value: object, reason: str) -> bool:
            """Report one refused part of the section."""
            try:
                shown = ReportValueFormatter.s_DescribeShape(value)
                return report.m_record(path, ImportAction.REJECTED, shown, None, reason)
            except Exception:
                return False
            finally:
                pass

        def record_applied(path: str, old: object, new: object) -> bool:
            """Report one part that was taken over; lists are shown by their shape."""
            try:
                return report.m_record(
                    path,
                    ImportAction.APPLIED,
                    ReportValueFormatter.s_DescribeShape(old) if isinstance(old, list) else old,
                    ReportValueFormatter.s_DescribeShape(new) if isinstance(new, list) else new,
                    SettingsImportConstants.MSG_APPLIED,
                )
            except Exception:
                return False
            finally:
                pass

        reader = EqPresetSectionReader(record_refused, record_applied)
        return reader.m_read(section, base)
    except Exception as exc:
        report.m_reject(ImportReportPaths.EQ_PRESETS, None, str(exc))
        return base
    finally:
        pass
