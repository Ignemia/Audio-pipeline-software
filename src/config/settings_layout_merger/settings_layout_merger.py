"""Merges the card places of an imported settings file onto the current ones."""

from typing import cast

from src.common import NodeIdNormalizer
from src.config.import_report_constants.enums import ImportAction
from src.config.import_report_paths import ImportReportPaths
from src.config.import_value_classifier import ImportValueClassifier
from src.config.node_position2_d import NodePosition2D
from src.config.node_settings_model import NodeSettingsModel
from src.config.report_value_formatter import ReportValueFormatter
from src.config.settings_import_constants import SettingsImportConstants
from src.config.settings_import_report import SettingsImportReport
from src.config.settings_json_keys import SettingsJsonKeys
from src.config.settings_value_domain_constants import SettingsValueDomainConstants


class SettingsLayoutMerger:
    """A card moves only when both of its coordinates are valid."""

    def m_merge(
        self,
        section: object,
        base_map: dict[str, NodePosition2D],
        known_nodes: dict[str, NodeSettingsModel],
        report: SettingsImportReport,
    ) -> dict[str, NodePosition2D]:
        """Merge canvas coordinates, clamping them into the NodePosition2D bounds."""
        try:
            merged = {
                key: NodePosition2D(pos.m_get_x(), pos.m_get_y())
                for key, pos in base_map.items()
            }
            if section is None:
                return merged
            if not isinstance(section, dict):
                report.m_record(
                    ImportReportPaths.LAYOUT,
                    ImportAction.REJECTED,
                    ReportValueFormatter.s_DescribeShape(section),
                    None,
                    SettingsImportConstants.MSG_INVALID_LAYOUT_SECTION,
                )
                return merged
            raw_positions = section.get(SettingsJsonKeys.NODE_POSITIONS)
            if raw_positions is None:
                return merged
            if not isinstance(raw_positions, dict):
                report.m_record(
                    ImportReportPaths.POSITIONS,
                    ImportAction.REJECTED,
                    ReportValueFormatter.s_DescribeShape(raw_positions),
                    None,
                    SettingsImportConstants.MSG_INVALID_POSITION_MAP,
                )
                return merged
            for raw_key, entry in raw_positions.items():
                nid = NodeIdNormalizer.s_Normalize(str(raw_key))
                dom_key = NodeIdNormalizer.s_ToDomNodeId(nid)
                path = ImportReportPaths.s_Join(ImportReportPaths.POSITIONS, str(raw_key))
                if nid not in known_nodes:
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
                        SettingsImportConstants.MSG_INVALID_POSITION_ENTRY,
                    )
                    continue
                coords = self.__m_clean_position_coords(entry, path, report)
                if coords is None:
                    continue
                pos_x, pos_y = coords
                merged[dom_key] = NodePosition2D(x=pos_x, y=pos_y)
            return merged
        except Exception as exc:
            report.m_reject(
                ImportReportPaths.POSITIONS,
                None,
                f"{SettingsImportConstants.MSG_SECTION_FAILED}: {exc}",
            )
            return {
                key: NodePosition2D(pos.m_get_x(), pos.m_get_y())
                for key, pos in base_map.items()
            }
        finally:
            pass

    def __m_clean_position_coords(
        self,
        entry: dict[str, object],
        path: str,
        report: SettingsImportReport,
    ) -> tuple[float, float] | None:
        """Classify both axes before writing so a half-valid entry never moves a card."""
        try:
            domain = SettingsValueDomainConstants.NODE_POSITION_DOMAIN
            checked = [
                (axis, entry.get(axis), ImportValueClassifier.s_Preview(domain, entry.get(axis)))
                for axis in (SettingsJsonKeys.X, SettingsJsonKeys.Y)
            ]
            if not all(outcome.m_is_accepted() for _axis, _raw, outcome in checked):
                report.m_record(
                    path,
                    ImportAction.REJECTED,
                    ReportValueFormatter.s_DescribeShape(entry),
                    None,
                    SettingsImportConstants.MSG_INVALID_POSITION_COORDS,
                )
                return None
            for axis, raw_value, outcome in checked:
                ImportValueClassifier.s_Record(
                    outcome, ImportReportPaths.s_Join(path, axis), raw_value, report
                )
            pos_x, pos_y = (cast(float, outcome.m_get_value()) for _axis, _raw, outcome in checked)
            return (pos_x, pos_y)
        except Exception:
            return None
        finally:
            pass
