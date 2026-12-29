"""Stateless helpers for TolerantSettingsLoader version and skipped content handling."""

from src.common import NodeIdNormalizer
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
from src.diagnostics import LoggedFailure, RuntimeEventCategory
from src.dsp_core import NodeIds, ServiceResult, StatusCode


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
            report.m_note_refusal(SettingsImportConstants.REFUSAL_NEWER_SCHEMA)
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
            return ServiceResult.s_Ok(Config_Drop_Upgrade_Defaults(raw, migrated))
        return ServiceResult.s_Ok(raw)
    except Exception as exc:
        return LoggedFailure.s_Unexpected(
            exc, RuntimeEventCategory.SETTINGS, SettingsImportConstants.MSG_VERSION_CHECK_FAILED
        )
    finally:
        pass


def Config_Drop_Upgrade_Defaults(
    raw: dict[str, object], upgraded: dict[str, object]
) -> dict[str, object]:
    """Return the upgraded file without the defaults and empty sections an upgrade filled in.

    A saved settings file needs them; an imported one must not reset what it does not name,
    nor report as skipped what it never had. Settings that are gone come back, so that the
    report names them.
    """
    try:
        kept = dict(upgraded)
        raw_global = raw.get(SettingsJsonKeys.GLOBAL)
        new_global = upgraded.get(SettingsJsonKeys.GLOBAL)
        profile = SettingsJsonKeys.USAGE_PROFILE
        old_global = raw_global if isinstance(raw_global, dict) else {}
        if isinstance(new_global, dict):
            removed = SettingsSchemaConstants.REMOVED_GLOBAL_FIELDS & old_global.keys()
            kept[SettingsJsonKeys.GLOBAL] = {
                **{
                    key: value
                    for key, value in new_global.items()
                    if key != profile or profile in old_global
                },
                **{key: old_global[key] for key in sorted(removed)},
            }

        raw_nodes = raw.get(SettingsJsonKeys.NODES)
        new_nodes = upgraded.get(SettingsJsonKeys.NODES)
        if isinstance(raw_nodes, dict) and isinstance(new_nodes, dict):
            kept[SettingsJsonKeys.NODES] = {
                raw_id: Config_Drop_Added_Params(raw_id, raw_nodes.get(raw_id), entry)
                for raw_id, entry in new_nodes.items()
            }

        raw_layout = raw.get(SettingsJsonKeys.LAYOUT)
        new_layout = upgraded.get(SettingsJsonKeys.LAYOUT)
        if isinstance(raw_layout, dict) and isinstance(new_layout, dict):
            old_places = raw_layout.get(SettingsJsonKeys.NODE_POSITIONS)
            new_places = new_layout.get(SettingsJsonKeys.NODE_POSITIONS)
            if isinstance(old_places, dict) and isinstance(new_places, dict):
                named = {NodeIdNormalizer.s_Normalize(str(raw_id)) for raw_id in old_places}
                kept[SettingsJsonKeys.LAYOUT] = {
                    **new_layout,
                    SettingsJsonKeys.NODE_POSITIONS: {
                        raw_id: place
                        for raw_id, place in new_places.items()
                        if NodeIdNormalizer.s_Normalize(str(raw_id)) in named
                    },
                }
        return {key: value for key, value in kept.items() if key in raw or value != {}}
    except Exception as exc:
        raise ValueError("Failed to drop the defaults of an upgrade") from exc
    finally:
        pass


def Config_Leaves_Setup(
    work: dict[str, object],
    before: dict[str, NodeSettingsModel],
    after: dict[str, NodeSettingsModel],
) -> bool:
    """Return whether the file changes a node without naming the setup its values belong to."""
    try:
        section = work.get(SettingsJsonKeys.GLOBAL)
        if isinstance(section, dict) and SettingsJsonKeys.USAGE_PROFILE in section:
            return False
        return any(
            node_id not in before or node.m_to_dict() != before[node_id].m_to_dict()
            for node_id, node in after.items()
        )
    except Exception as exc:
        raise ValueError("Failed to compare the nodes of a settings file") from exc
    finally:
        pass


def Config_Drop_Added_Params(raw_id: str, raw_entry: object, entry: object) -> object:
    """Return a node entry of the upgraded file with only the parameters the file explains."""
    try:
        if not isinstance(raw_entry, dict) or not isinstance(entry, dict):
            return entry
        params = entry.get(SettingsJsonKeys.PARAMS)
        if not isinstance(params, dict):
            return entry
        raw_params = raw_entry.get(SettingsJsonKeys.PARAMS)
        named = set(raw_params) if isinstance(raw_params, dict) else set()
        sources = SettingsImportConstants.UPGRADED_FROM.get(
            NodeIdNormalizer.s_Normalize(raw_id), {}
        )
        return {
            **entry,
            SettingsJsonKeys.PARAMS: {
                key: value
                for key, value in params.items()
                if key in named or sources.get(key) in named
            },
        }
    except Exception as exc:
        raise ValueError(f"Failed to read the upgraded node '{raw_id}'") from exc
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


def Config_Drop_Missing_Own_Preset(
    nodes: dict[str, NodeSettingsModel],
    presets: EqPresetLibraryModel,
    report: SettingsImportReport,
) -> dict[str, NodeSettingsModel]:
    """Return nodes with the equalizer on Custom when the own preset it names is not there.

    A preset of the file can be refused or missing; the curve stays, as after deleting one.
    """
    try:
        equalizer = nodes.get(NodeIds.EQ)
        if equalizer is None or not presets.m_is_missing(equalizer.m_get_active_preset()):
            return nodes
        report.m_add_note(SettingsImportConstants.MSG_EQ_OWN_PRESET_MISSING)
        return {**nodes, NodeIds.EQ: equalizer.m_with_updates(active_preset=None)}
    except Exception as exc:
        raise ValueError("Failed to check the preset of the equalizer") from exc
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
        reason = LoggedFailure.s_Answer(
            SettingsImportConstants.MSG_SECTION_FAILED, exc, RuntimeEventCategory.SETTINGS
        ).m_get_message()
        report.m_reject(ImportReportPaths.EQ_PRESETS, None, reason)
        return base
    finally:
        pass
