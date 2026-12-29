"""Side-effect-free merge of a partial settings file onto a baseline document."""

from src.config.import_report_paths import ImportReportPaths
from src.config.removed_detector_replacer import RemovedDetectorReplacer
from src.config.runtime_environment_policy import RuntimeEnvironmentPolicy
from src.config.settings_document_editor import SettingsDocumentEditor
from src.config.settings_global_merger import SettingsGlobalMerger
from src.config.settings_graph_merger import SettingsGraphMerger
from src.config.settings_import_constants import SettingsImportConstants
from src.config.settings_import_report import SettingsImportReport
from src.config.settings_json_keys import SettingsJsonKeys
from src.config.settings_layout_merger import SettingsLayoutMerger
from src.config.settings_node_merger import SettingsNodeMerger
from src.config.settings_schema_constants import SettingsSchemaConstants
from src.config.settings_value_domain_resolver import SettingsValueDomainResolver
from src.config.tolerant_settings_loader.utils import (
    Config_Drop_Missing_Own_Preset,
    Config_Leaves_Setup,
    Config_Merge_Eq_Presets,
    Config_Record_Skipped_Content,
    Config_Resolve_Version,
)
from src.config.user_settings_document import UserSettingsDocument
from src.diagnostics import LoggedFailure, RuntimeEventCategory
from src.dsp_core import ServiceResult, StatusCode
from src.dsp_graph import INodeGraphView


class TolerantSettingsLoader:
    """Checks the version and hands every section to its merger; changes nothing live."""

    def __init__(
        self,
        graph: INodeGraphView | None = None,
        env_policy: RuntimeEnvironmentPolicy | None = None,
    ) -> None:
        """Initialize tolerant settings loader."""
        try:
            domains = SettingsValueDomainResolver()
            self.__m_global_merger: SettingsGlobalMerger = SettingsGlobalMerger(domains)
            self.__m_node_merger: SettingsNodeMerger = SettingsNodeMerger(domains)
            self.__m_layout_merger: SettingsLayoutMerger = SettingsLayoutMerger()
            self.__m_graph_merger: SettingsGraphMerger = SettingsGraphMerger(graph, env_policy)
        except Exception as exc:
            raise ValueError("Failed to initialize TolerantSettingsLoader") from exc
        finally:
            pass

    def m_load(
        self,
        raw: object,
        current: UserSettingsDocument,
        report: SettingsImportReport,
    ) -> ServiceResult[UserSettingsDocument]:
        """Migrate, merge, clamp, report; refuse a non-object root or a newer schema_version."""
        try:
            document = report.m_take_object(
                ImportReportPaths.ROOT, raw, SettingsImportConstants.MSG_ROOT_NOT_OBJECT
            )
            if document is None:
                return ServiceResult.s_Err(
                    SettingsImportConstants.MSG_ROOT_NOT_OBJECT,
                    code=StatusCode.INVALID_PARAMETER,
                )

            resolved = Config_Resolve_Version(document, report)
            work = resolved.m_get_data()
            if resolved.m_is_err() or work is None:
                return resolved.m_as_error()
            work, was_replaced = RemovedDetectorReplacer.s_Replace(work)
            if was_replaced:
                report.m_add_note(SettingsSchemaConstants.MSG_DETECTOR_REMOVED)

            merged_nodes = self.__m_node_merger.m_merge(
                work.get(SettingsJsonKeys.NODES),
                current.m_get_nodes(),
                report,
            )
            merged_global = self.__m_global_merger.m_merge(
                work.get(SettingsJsonKeys.GLOBAL),
                current.m_get_global_settings(),
                report,
            )
            if Config_Leaves_Setup(work, current.m_get_nodes(), merged_nodes):
                merged_global = SettingsDocumentEditor.s_LeaveSetup(merged_global)
            active_nodes, edges = self.__m_graph_merger.m_merge(
                work.get(SettingsJsonKeys.GRAPH),
                current,
                merged_nodes,
                report,
            )
            merged_positions = self.__m_layout_merger.m_merge(
                work.get(SettingsJsonKeys.LAYOUT),
                current.m_get_node_positions(),
                merged_nodes,
                report,
            )
            eq_presets = Config_Merge_Eq_Presets(
                work.get(SettingsJsonKeys.EQ_PRESETS), current.m_get_eq_presets(), report
            )
            merged_nodes = Config_Drop_Missing_Own_Preset(merged_nodes, eq_presets, report)
            Config_Record_Skipped_Content(work, report)

            merged = current.m_with_updates(
                global_settings=merged_global,
                nodes=merged_nodes,
                active_nodes=active_nodes,
                edges=edges,
                node_positions=merged_positions,
                eq_presets=eq_presets,
            )
            return ServiceResult.s_Ok(merged, SettingsImportConstants.MSG_IMPORT_OK)
        except Exception as exc:
            return LoggedFailure.s_Unexpected(
                exc, RuntimeEventCategory.SETTINGS, SettingsImportConstants.MSG_ROOT_NOT_OBJECT
            )
        finally:
            pass
