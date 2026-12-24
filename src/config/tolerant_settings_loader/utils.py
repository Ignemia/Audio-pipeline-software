"""Stateless helpers for TolerantSettingsLoader version and skipped content handling."""

from src.config.enums import ImportAction
from src.config.eq_own_preset import EqOwnPreset
from src.config.eq_preset_library_constants import EqPresetLibraryConstants
from src.config.eq_preset_library_model import EqPresetLibraryModel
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


def Config_Merge_Eq_Presets(
    section: object,
    base: EqPresetLibraryModel,
    report: SettingsImportReport,
) -> EqPresetLibraryModel:
    """Add or replace own presets by id and take over the file's list of hidden ones.

    A bad entry is reported and left out; the presets already here are never deleted.
    """
    try:
        keys = EqPresetLibraryConstants
        root = SettingsImportConstants.PATH_EQ_PRESETS

        def reject(path: str, value: object, reason: str) -> bool:
            """Report one refused part of the section."""
            try:
                shown = ReportValueFormatter.s_DescribeShape(value)
                return report.m_record(path, ImportAction.REJECTED, shown, None, reason)
            except Exception:
                return False
            finally:
                pass

        if section is None:
            return base
        if not isinstance(section, dict):
            reject(root, section, keys.MSG_SECTION)
            return base
        for key, value in section.items():
            if key not in (keys.KEY_OWN, keys.KEY_HIDDEN):
                reject(f"{root}.{key}", value, keys.MSG_UNKNOWN_KEY)

        library = base
        own = section.get(keys.KEY_OWN, [])
        if not isinstance(own, list):
            reject(f"{root}.{keys.KEY_OWN}", own, keys.MSG_LIST)
            own = []
        for index, entry in enumerate(own):
            path = f"{root}.{keys.KEY_OWN}[{index}]"
            parsed = EqOwnPreset.s_FromDict(entry)
            preset = parsed.m_get_data()
            if parsed.m_is_err() or preset is None:
                reject(path, entry, parsed.m_get_message())
                continue
            added = library.m_with_own(preset)
            grown = added.m_get_data()
            if added.m_is_err() or grown is None:
                reject(path, entry, added.m_get_message())
                continue
            library = grown
            report.m_record(
                path,
                ImportAction.APPLIED,
                None,
                preset.m_get_title(),
                SettingsImportConstants.MSG_APPLIED,
            )

        if keys.KEY_HIDDEN not in section:
            return library
        hidden = section[keys.KEY_HIDDEN]
        path = f"{root}.{keys.KEY_HIDDEN}"
        if not isinstance(hidden, list):
            reject(path, hidden, keys.MSG_LIST)
            return library
        chosen = EqPresetLibraryModel(library.m_get_own())
        for index, preset_id in enumerate(hidden):
            changed = chosen.m_with_builtin_hidden(preset_id, True)
            grown = changed.m_get_data()
            if changed.m_is_err() or grown is None:
                reject(f"{path}[{index}]", preset_id, keys.MSG_UNKNOWN_HIDDEN)
                continue
            chosen = grown
        if chosen.m_get_hidden_builtins() != library.m_get_hidden_builtins():
            report.m_record(
                path,
                ImportAction.APPLIED,
                ReportValueFormatter.s_DescribeShape(list(library.m_get_hidden_builtins())),
                ReportValueFormatter.s_DescribeShape(hidden),
                SettingsImportConstants.MSG_APPLIED,
            )
        return chosen
    except Exception as exc:
        report.m_record(
            SettingsImportConstants.PATH_EQ_PRESETS, ImportAction.REJECTED, None, None, str(exc)
        )
        return base
    finally:
        pass
