"""Side-effect-free merge of a partial settings file onto a baseline document."""

from src.config.enums import ImportAction
from src.config.eq_preset_library_constants import EqPresetLibraryConstants
from src.config.global_settings_model import GlobalSettingsModel
from src.config.import_classification import ImportClassification
from src.config.import_field_domain import ImportFieldDomain
from src.config.import_report_paths import ImportReportPaths
from src.config.node_position2_d import NodePosition2D
from src.config.node_settings_model import NodeSettingsModel
from src.config.report_value_formatter import ReportValueFormatter
from src.config.runtime_environment_policy import RuntimeEnvironmentPolicy
from src.config.settings_graph_merger import SettingsGraphMerger
from src.config.settings_graph_merger.utils import (
    Config_Join_Path,
    Config_Preview_And_Record,
    Config_Preview_Classification,
)
from src.config.settings_import_constants import SettingsImportConstants
from src.config.settings_import_report import SettingsImportReport
from src.config.settings_json_keys import SettingsJsonKeys
from src.config.settings_value_domain_resolver import SettingsValueDomainResolver
from src.config.tolerant_settings_loader.utils import (
    Config_Merge_Eq_Presets,
    Config_Record_Skipped_Content,
    Config_Resolve_Version,
)
from src.config.user_settings_document import UserSettingsDocument
from src.dsp_core import NodeIds, ServiceResult, StatusCode
from src.dsp_graph import AudioGraphService, GraphEdge
from src.dsp_nodes.eq import EqParameterConfig


class TolerantSettingsLoader:
    """Side-effect-free merge of a partial settings file onto a baseline document."""

    def __init__(
        self,
        domains: SettingsValueDomainResolver | None = None,
        graph: AudioGraphService | None = None,
        env_policy: RuntimeEnvironmentPolicy | None = None,
    ) -> None:
        """Initialize tolerant settings loader."""
        try:
            self.__m_domains: SettingsValueDomainResolver = (
                domains if domains is not None else SettingsValueDomainResolver()
            )
            self.__m_graph_merger: SettingsGraphMerger = SettingsGraphMerger(
                domains=self.__m_domains,
                graph=graph,
                env_policy=env_policy,
            )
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
        """Migrate, merge, clamp and report; only a future schema_version refuses the file."""
        try:
            if not isinstance(raw, dict):
                report.m_record(
                    ImportReportPaths.ROOT,
                    ImportAction.REJECTED,
                    ReportValueFormatter.s_DescribeShape(raw),
                    None,
                    SettingsImportConstants.MSG_ROOT_NOT_OBJECT,
                )
                return ServiceResult.s_Err(
                    SettingsImportConstants.MSG_ROOT_NOT_OBJECT,
                    code=StatusCode.INVALID_PARAMETER,
                )

            work = Config_Resolve_Version(raw, report)
            if work is None:
                return ServiceResult.s_Err(
                    SettingsImportConstants.MSG_VERSION_FUTURE,
                    code=StatusCode.INVALID_PARAMETER,
                )

            merged_nodes = self.m_merge_nodes(
                work.get(SettingsJsonKeys.NODES),
                current.m_get_nodes(),
                report,
            )
            merged_global = self.m_merge_global(
                work.get(SettingsJsonKeys.GLOBAL),
                current.m_get_global_settings(),
                report,
            )
            active_nodes, edges = self.m_merge_graph(
                work.get(SettingsJsonKeys.GRAPH),
                current,
                merged_nodes,
                report,
            )
            merged_positions = self.m_merge_positions(
                work.get(SettingsJsonKeys.LAYOUT),
                current.m_get_node_positions(),
                merged_nodes,
                report,
            )
            eq_presets = Config_Merge_Eq_Presets(
                work.get(SettingsJsonKeys.EQ_PRESETS), current.m_get_eq_presets(), report
            )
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
            return ServiceResult.s_Err(
                f"{SettingsImportConstants.MSG_ROOT_NOT_OBJECT}: {exc}",
                code=StatusCode.ERROR,
            )
        finally:
            pass

    def m_merge_global(
        self,
        section: object,
        base: GlobalSettingsModel,
        report: SettingsImportReport,
    ) -> GlobalSettingsModel:
        """Apply every in-domain global field onto the current model, one field at a time."""
        try:
            merged = base.m_clone()
            if section is None:
                return merged
            if not isinstance(section, dict):
                report.m_record(
                    ImportReportPaths.GLOBAL,
                    ImportAction.REJECTED,
                    ReportValueFormatter.s_DescribeShape(section),
                    None,
                    SettingsImportConstants.MSG_INVALID_GLOBAL_SECTION,
                )
                return merged
            for raw_key, raw_value in section.items():
                key = str(raw_key)
                path = Config_Join_Path(ImportReportPaths.GLOBAL, key)
                domain = self.__m_domains.m_resolve_global_field(key)
                if domain is None:
                    report.m_record(
                        path,
                        ImportAction.REJECTED,
                        ReportValueFormatter.s_DescribeValue(raw_value),
                        None,
                        SettingsImportConstants.MSG_UNKNOWN_KEY,
                    )
                    continue
                outcome = self.m_classify(domain, raw_value, path, report)
                if not outcome.m_is_accepted():
                    continue
                upd_res = merged.m_with_updates({key: outcome.m_get_value()})
                updated = upd_res.m_get_data()
                if upd_res.m_is_err() or updated is None:
                    report.m_record(
                        path,
                        ImportAction.REJECTED,
                        ReportValueFormatter.s_DescribeValue(raw_value),
                        None,
                        upd_res.m_get_message(),
                    )
                    continue
                merged = updated
            return merged
        except Exception:
            return base.m_clone()
        finally:
            pass

    def m_merge_nodes(
        self,
        section: object,
        base_map: dict[str, NodeSettingsModel],
        report: SettingsImportReport,
    ) -> dict[str, NodeSettingsModel]:
        """Merge each referenced node onto its current model without touching siblings."""
        try:
            from src.api import NodeIdNormalizer

            merged = {nid: model.m_clone() for nid, model in base_map.items()}
            if section is None:
                return merged
            if not isinstance(section, dict):
                report.m_record(
                    ImportReportPaths.NODES,
                    ImportAction.REJECTED,
                    ReportValueFormatter.s_DescribeShape(section),
                    None,
                    SettingsImportConstants.MSG_INVALID_NODES_SECTION,
                )
                return merged
            for raw_id, entry in section.items():
                nid = NodeIdNormalizer.s_Normalize(str(raw_id))
                path = Config_Join_Path(ImportReportPaths.NODES, nid)
                anchor = merged.get(nid)
                if anchor is None:
                    report.m_record(
                        path,
                        ImportAction.REJECTED,
                        ReportValueFormatter.s_DescribeShape(entry),
                        None,
                        SettingsImportConstants.MSG_NODE_UNRECOGNISED,
                    )
                    continue
                if not isinstance(entry, dict):
                    report.m_record(
                        path,
                        ImportAction.REJECTED,
                        ReportValueFormatter.s_DescribeShape(entry),
                        None,
                        SettingsImportConstants.MSG_INVALID_NODE_ENTRY,
                    )
                    continue
                refusals = self.__m_find_refusals(nid, entry, anchor)
                cleaned = self.__m_clean_node_entry(nid, entry, path, report, refusals)
                if not cleaned:
                    continue
                if self.__m_is_preset_outdated(nid, cleaned, anchor):
                    cleaned[SettingsJsonKeys.ACTIVE_PRESET] = None
                merge_res = NodeSettingsModel.s_FromDict(nid, cleaned, base=anchor)
                parsed_node = merge_res.m_get_data()
                if merge_res.m_is_err() or parsed_node is None:
                    report.m_record(
                        path,
                        ImportAction.REJECTED,
                        None,
                        None,
                        merge_res.m_get_message(),
                    )
                    continue
                merged[nid] = parsed_node
            return merged
        except Exception:
            return {nid: model.m_clone() for nid, model in base_map.items()}
        finally:
            pass

    def __m_find_refusals(
        self, node_id: str, entry: dict[str, object], current: NodeSettingsModel
    ) -> dict[str, str]:
        """Return the reason per key that is refused although its value alone may be valid.

        An equalizer curve is taken over as a whole: when a part is wrong or the parts do not
        fit together (counting the current values the file leaves out), all of it is refused.
        The name of another preset is refused when the file brings no curve for it.
        """
        refused = dict.fromkeys(
            SettingsImportConstants.EQ_CURVE_FIELDS, SettingsImportConstants.MSG_EQ_CURVE_REFUSED
        )
        try:
            raw_params = entry.get(SettingsJsonKeys.PARAMS)
            if node_id != NodeIds.EQ:
                return {}
            if raw_params is None:
                raw_params = {}
            if not isinstance(raw_params, dict):
                return refused
            curve: dict[str, object] = {}
            for key in EqPresetLibraryConstants.CURVE_KEYS:
                if key not in raw_params:
                    continue
                domain = self.__m_domains.m_resolve_node_field(node_id, key)
                if domain is None:
                    return refused
                outcome = self.m_preview_classification(domain, raw_params[key])
                if not outcome.m_is_accepted():
                    return refused
                curve[key] = outcome.m_get_value()
            if not curve:
                name = entry.get(SettingsJsonKeys.ACTIVE_PRESET)
                if name is None or name == current.m_get_active_preset():
                    return {}
                return {
                    SettingsJsonKeys.ACTIVE_PRESET: (
                        SettingsImportConstants.MSG_EQ_PRESET_WITHOUT_CURVE
                    )
                }
            together = {**current.m_get_params(), **curve}
            return {} if EqParameterConfig().m_check_consistency(together).m_is_ok() else refused
        except Exception:
            return refused
        finally:
            pass

    def __m_is_preset_outdated(
        self, node_id: str, cleaned: dict[str, object], current: NodeSettingsModel
    ) -> bool:
        """Whether the accepted values change the equalizer curve without naming its preset."""
        try:
            params = cleaned.get(SettingsJsonKeys.PARAMS)
            if node_id != NodeIds.EQ or not isinstance(params, dict):
                return False
            if SettingsJsonKeys.ACTIVE_PRESET in cleaned:
                return False
            current_params = current.m_get_params()
            return any(
                key in params and params[key] != current_params.get(key)
                for key in EqPresetLibraryConstants.CURVE_KEYS
            )
        except Exception:
            return True
        finally:
            pass

    def __m_clean_node_entry(
        self,
        node_id: str,
        entry: dict[str, object],
        path: str,
        report: SettingsImportReport,
        refusals: dict[str, str],
    ) -> dict[str, object]:
        """Keep only in-domain control keys and parameters that refusals does not name."""
        try:
            cleaned: dict[str, object] = {}
            for control_key in (
                SettingsJsonKeys.ENABLED,
                SettingsJsonKeys.BYPASSED,
                SettingsJsonKeys.MODE,
                SettingsJsonKeys.ACTIVE_PRESET,
            ):
                if control_key not in entry:
                    continue
                domain = self.__m_domains.m_resolve_node_control(control_key)
                if domain is None:
                    continue
                control_path = Config_Join_Path(path, control_key)
                outcome = self.m_classify(
                    domain, entry[control_key], control_path, report, refusals.get(control_key, "")
                )
                if outcome.m_is_accepted():
                    cleaned[control_key] = outcome.m_get_value()

            raw_params = entry.get(SettingsJsonKeys.PARAMS)
            if raw_params is None:
                return cleaned
            params_path = Config_Join_Path(path, SettingsJsonKeys.PARAMS)
            if not isinstance(raw_params, dict):
                report.m_record(
                    params_path,
                    ImportAction.REJECTED,
                    ReportValueFormatter.s_DescribeShape(raw_params),
                    None,
                    SettingsImportConstants.MSG_INVALID_PARAMS_SECTION,
                )
                return cleaned
            accepted: dict[str, object] = {}
            for raw_key, raw_value in raw_params.items():
                key = str(raw_key)
                field_path = Config_Join_Path(params_path, key)
                domain = self.__m_domains.m_resolve_node_field(node_id, key)
                if domain is None:
                    report.m_record(
                        field_path,
                        ImportAction.REJECTED,
                        ReportValueFormatter.s_DescribeValue(raw_value),
                        None,
                        SettingsImportConstants.MSG_UNKNOWN_KEY,
                    )
                    continue
                outcome = self.m_classify(
                    domain, raw_value, field_path, report, refusals.get(key, "")
                )
                if outcome.m_is_accepted():
                    accepted[key] = outcome.m_get_value()
            if accepted:
                cleaned[SettingsJsonKeys.PARAMS] = accepted
            return cleaned
        except Exception:
            return {}
        finally:
            pass

    def m_merge_graph(
        self,
        section: object,
        current: UserSettingsDocument,
        known_nodes: dict[str, NodeSettingsModel],
        report: SettingsImportReport,
    ) -> tuple[list[str], list[GraphEdge]]:
        """Delegate graph merge to SettingsGraphMerger."""
        try:
            return self.__m_graph_merger.m_merge_graph(section, current, known_nodes, report)
        except Exception:
            return (list(current.m_get_active_nodes()), list(current.m_get_edges()))
        finally:
            pass

    def m_merge_positions(
        self,
        section: object,
        base_map: dict[str, NodePosition2D],
        known_nodes: dict[str, NodeSettingsModel],
        report: SettingsImportReport,
    ) -> dict[str, NodePosition2D]:
        """Delegate coordinate merge to SettingsGraphMerger."""
        try:
            return self.__m_graph_merger.m_merge_positions(
                section, base_map, known_nodes, report
            )
        except Exception:
            return {
                key: NodePosition2D(pos.m_get_x(), pos.m_get_y())
                for key, pos in base_map.items()
            }
        finally:
            pass

    def m_preview_classification(
        self,
        domain: ImportFieldDomain,
        raw: object,
    ) -> ImportClassification:
        """Decide one value's disposition, including its report wording, without recording it."""
        try:
            return Config_Preview_Classification(domain, raw)
        except Exception as exc:
            return ImportClassification(False, None, ImportAction.REJECTED, str(exc))
        finally:
            pass

    def m_classify(
        self,
        domain: ImportFieldDomain,
        raw: object,
        path: str,
        report: SettingsImportReport,
        refusal: str = "",
    ) -> ImportClassification:
        """Decide one field's disposition and record exactly one report entry for it.

        A refusal is the reason to reject the value even when it is valid by itself.
        """
        try:
            outcome = self.m_preview_classification(domain, raw)
            if refusal and outcome.m_is_accepted():
                outcome = ImportClassification(False, None, ImportAction.REJECTED, refusal)
            Config_Preview_And_Record(outcome, path, raw, report)
            return outcome
        except Exception as exc:
            return ImportClassification(False, None, ImportAction.REJECTED, str(exc))
        finally:
            pass
