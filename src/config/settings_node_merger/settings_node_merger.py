"""Merges the nodes section of an imported settings file onto the current nodes."""

from src.common import NodeIdNormalizer
from src.config.eq_curve_import_rules import EqCurveImportRules
from src.config.import_classification import ImportClassification
from src.config.import_report_constants.enums import ImportAction
from src.config.import_report_paths import ImportReportPaths
from src.config.import_value_classifier import ImportValueClassifier
from src.config.node_settings_model import NodeSettingsModel
from src.config.settings_export_constants import SettingsExportConstants
from src.config.settings_import_constants import SettingsImportConstants
from src.config.settings_import_report import SettingsImportReport
from src.config.settings_json_keys import SettingsJsonKeys
from src.config.settings_value_domain_resolver import SettingsValueDomainResolver
from src.dsp_core import NodeIds, RemovedSettingsConstants
from src.dsp_nodes.limiter import LimiterConstants, LimiterParamKeys, LimiterReactionMode


class SettingsNodeMerger:
    """Takes over each valid value on its own; an equalizer curve only as a whole."""

    def __init__(self, domains: SettingsValueDomainResolver) -> None:
        """Bind the accepted values of every setting."""
        try:
            self.__m_domains: SettingsValueDomainResolver = domains
            self.__m_eq_curve_rules: EqCurveImportRules = EqCurveImportRules(domains)
        except Exception as exc:
            raise ValueError("Failed to initialize SettingsNodeMerger") from exc
        finally:
            pass

    def m_merge(
        self,
        section: object,
        base_map: dict[str, NodeSettingsModel],
        report: SettingsImportReport,
    ) -> dict[str, NodeSettingsModel]:
        """Merge each referenced node onto its current model without touching siblings."""
        try:
            report.m_begin_section()
            merged = dict(base_map)
            if section is None:
                return merged
            entries = report.m_take_object(
                ImportReportPaths.NODES,
                section,
                SettingsImportConstants.MSG_INVALID_NODES_SECTION,
            )
            if entries is None:
                return merged
            for raw_id, raw_entry in entries.items():
                nid = NodeIdNormalizer.s_Normalize(str(raw_id))
                path = ImportReportPaths.s_Join(ImportReportPaths.NODES, nid)
                anchor = merged.get(nid)
                if anchor is None:
                    report.m_reject(path, raw_entry, SettingsImportConstants.MSG_NODE_UNRECOGNISED)
                    continue
                entry = report.m_take_object(
                    path, raw_entry, SettingsImportConstants.MSG_INVALID_NODE_ENTRY
                )
                if entry is None:
                    continue
                entry = NodeSettingsModel.s_NameAsToday(nid, entry)
                refusals = self.__m_eq_curve_rules.m_find_refusals(nid, entry, anchor)
                lines: list[tuple[str, object, ImportClassification]] = []
                cleaned = self.__m_clean_node_entry(nid, entry, path, report, refusals, lines)
                if not cleaned:
                    self.c_RecordLines(lines, report)
                    continue
                if self.__m_eq_curve_rules.m_is_preset_outdated(nid, cleaned, anchor):
                    cleaned[SettingsJsonKeys.ACTIVE_PRESET] = None
                self.c_AddLimiterTimes(nid, cleaned, anchor)
                merge_res = NodeSettingsModel.s_FromDict(nid, cleaned, base=anchor)
                parsed_node = merge_res.m_get_data()
                if merge_res.m_is_err() or parsed_node is None:
                    self.c_RecordLines(lines, report, merge_res.m_get_message())
                    continue
                merged[nid] = self.c_PutFileValuesLast(parsed_node, cleaned)
                self.c_RecordLines(lines, report)
            return merged
        except Exception as exc:
            report.m_fail_section(
                ImportReportPaths.NODES,
                f"{SettingsImportConstants.MSG_SECTION_FAILED}: {exc}",
            )
            return dict(base_map)
        finally:
            pass

    def __m_clean_node_entry(
        self,
        node_id: str,
        entry: dict[str, object],
        path: str,
        report: SettingsImportReport,
        refusals: dict[str, str],
        lines: list[tuple[str, object, ImportClassification]],
    ) -> dict[str, object]:
        """Keep only in-domain control keys and parameters that refusals does not name.

        The report line of each goes to lines: it is written once the model took the values.
        """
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
                control_path = ImportReportPaths.s_Join(path, control_key)
                outcome = ImportValueClassifier.s_Preview(
                    domain, entry[control_key], refusals.get(control_key, "")
                )
                lines.append((control_path, entry[control_key], outcome))
                if outcome.m_is_accepted():
                    cleaned[control_key] = outcome.m_get_value()

            raw_params = entry.get(SettingsJsonKeys.PARAMS)
            if raw_params is None:
                return cleaned
            params_path = ImportReportPaths.s_Join(path, SettingsJsonKeys.PARAMS)
            params = report.m_take_object(
                params_path, raw_params, SettingsImportConstants.MSG_INVALID_PARAMS_SECTION
            )
            if params is None:
                return cleaned
            accepted: dict[str, object] = {}
            local_keys = SettingsExportConstants.LOCAL_PARAMS.get(node_id, frozenset())
            removed_keys = RemovedSettingsConstants.REMOVED_PARAMS.get(node_id, frozenset())
            for raw_key, raw_value in params.items():
                key = str(raw_key)
                field_path = ImportReportPaths.s_Join(params_path, key)
                if key in local_keys or key in removed_keys:
                    reason = (
                        SettingsImportConstants.MSG_SKIPPED_REMOVED_PARAM
                        if key in removed_keys
                        else SettingsImportConstants.MSG_SKIPPED_LOCAL_PARAM
                    )
                    skipped = ImportClassification(False, None, ImportAction.SKIPPED, reason)
                    lines.append((field_path, raw_value, skipped))
                    continue
                domain = self.__m_domains.m_resolve_node_field(node_id, key)
                if domain is None:
                    unknown = ImportClassification(
                        False, reason=SettingsImportConstants.MSG_UNKNOWN_KEY
                    )
                    lines.append((field_path, raw_value, unknown))
                    continue
                outcome = ImportValueClassifier.s_Preview(domain, raw_value, refusals.get(key, ""))
                lines.append((field_path, raw_value, outcome))
                if outcome.m_is_accepted():
                    accepted[key] = outcome.m_get_value()
            if accepted:
                cleaned[SettingsJsonKeys.PARAMS] = accepted
            return cleaned
        except Exception as exc:
            lines.clear()  # the values of this node are not taken over
            report.m_reject(
                path,
                None,
                f"{SettingsImportConstants.MSG_SECTION_FAILED}: {exc}",
            )
            return {}
        finally:
            pass

    @staticmethod
    def c_AddLimiterTimes(
        node_id: str, cleaned: dict[str, object], current: NodeSettingsModel
    ) -> bool:
        """Add the times of a newly named limiter mode, so that the kept ones do not undo it.

        True when some were added; the times that the file names itself stay.
        """
        try:
            named = cleaned.get(SettingsJsonKeys.PARAMS)
            if node_id != NodeIds.LIMITER or not isinstance(named, dict):
                return False
            raw_mode = named.get(LimiterParamKeys.REACTION_MODE)
            mode = LimiterReactionMode.s_TryFromStr(raw_mode)
            if mode is None or raw_mode == current.m_get_params().get(
                LimiterParamKeys.REACTION_MODE
            ):
                return False
            timing = LimiterConstants.TIMINGS[mode]
            named.setdefault(LimiterParamKeys.RELEASE, timing.m_release_ms)
            named.setdefault(LimiterParamKeys.LOOKAHEAD, timing.m_lookahead_ms)
            named.setdefault(LimiterParamKeys.HOLD_MS, timing.m_hold_ms)
            return True
        except Exception as exc:
            raise ValueError("Failed to add the times of the limiter mode") from exc
        finally:
            pass

    @staticmethod
    def c_RecordLines(
        lines: list[tuple[str, object, ImportClassification]],
        report: SettingsImportReport,
        refusal: str = "",
    ) -> bool:
        """Write the line of each field; with a refusal, an accepted value is a rejected one."""
        try:
            for path, raw, outcome in lines:
                if refusal and outcome.m_is_accepted():
                    outcome = ImportClassification(False, None, ImportAction.REJECTED, refusal)
                ImportValueClassifier.s_Record(outcome, path, raw, report)
            return True
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def c_PutFileValuesLast(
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
