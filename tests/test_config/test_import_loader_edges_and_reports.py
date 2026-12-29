"""Unit tests for TolerantSettingsLoader version refusal, graph edge filtering, and reports."""

import itertools
import json

import pytest

from src.api import ApiRouteConstants, HttpStatusMapper
from src.config import (
    DefaultSettingsFactory,
    ImportAction,
    ImportReportConstants,
    ImportReportJsonKeys,
    SettingsImportConstants,
    SettingsImportReport,
    SettingsJsonKeys,
    SettingsSchemaConstants,
    UserSettingsDocument,
)
from src.config.import_report_paths import ImportReportPaths
from src.dsp_core import NodeIds, ServiceResult, StatusCode
from src.dsp_graph import GraphConstants, GraphJsonKeys
from tests.support.damaged_import_cases import DamagedImportCases
from tests.support.import_loader_constants import ImportLoaderConstants
from tests.support.loader_probe import LoaderProbe


class TestTolerantImportEdgeAndReportMatrix:
    """Version refusal, out-of-scope skipping, graph edge pruning, and report invariants."""

    def setup_method(self) -> bool:
        """Build baseline settings snapshot with tuned compressor threshold."""
        try:
            baseline = DefaultSettingsFactory.s_CreateDefaultDocument()
            nodes = baseline.m_get_nodes()
            tuned_comp = nodes[NodeIds.COMP].m_with_updates(
                params={"thresh": ImportLoaderConstants.TUNED_COMP_THRESH}
            )
            self.m_current: UserSettingsDocument = baseline.m_with_updates(
                nodes={**nodes, NodeIds.COMP: tuned_comp}
            )
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_merge(self, payload: object) -> LoaderProbe:
        """Run TolerantSettingsLoader against stored baseline snapshot."""
        try:
            return LoaderProbe(self.m_current, payload)
        except Exception:
            raise
        finally:
            pass

    def m_path_of(self, *segments: str) -> str:
        """Join report path segments with the catalog separator."""
        try:
            return ImportReportPaths.SEPARATOR.join(segments)
        except Exception:
            raise
        finally:
            pass

    def test_future_schema_version_refuses_the_whole_file(self) -> None:
        """Verify newer schema_version refuses the entire import cleanly as INVALID_PARAMETER."""
        try:
            result = self.__m_merge(
                {
                    SettingsJsonKeys.SCHEMA_VERSION: ImportLoaderConstants.FUTURE_SCHEMA_VERSION,
                    SettingsJsonKeys.NODES: {
                        NodeIds.GATE: {SettingsJsonKeys.PARAMS: {"thresh": -5.0}}
                    },
                }
            )
            assert result.m_result.m_is_err()
            assert result.m_result.m_get_code() == StatusCode.INVALID_PARAMETER
            assert result.m_get_document() is None
            assert result.m_get_paths(ImportAction.REJECTED) == [SettingsJsonKeys.SCHEMA_VERSION]
            as_response: ServiceResult[dict[str, object]] = ServiceResult.s_Err(
                result.m_result.m_get_message(),
                code=result.m_result.m_get_code(),
                data={},
            )
            assert HttpStatusMapper.s_MapStatus(as_response) == ApiRouteConstants.HTTP_BAD_REQUEST
        except Exception:
            raise
        finally:
            pass

    def test_missing_and_unparsable_schema_version_are_best_effort(self) -> None:
        """Verify missing and unparsable schema_version notes still merge valid fields."""
        try:
            missing = self.__m_merge(
                {
                    SettingsJsonKeys.NODES: {
                        NodeIds.GATE: {SettingsJsonKeys.PARAMS: {"thresh": -44.0}}
                    }
                }
            )
            assert missing.m_result.m_is_ok()
            assert SettingsImportConstants.MSG_VERSION_ABSENT in missing.m_get_notes()
            assert missing.m_get_params(NodeIds.GATE)["thresh"] == -44.0

            for raw_version in (
                ImportLoaderConstants.UNPARSABLE_SCHEMA_VERSION,
                ImportLoaderConstants.NEGATIVE_SCHEMA_VERSION,
            ):
                result = self.__m_merge(
                    {
                        SettingsJsonKeys.SCHEMA_VERSION: raw_version,
                        SettingsJsonKeys.NODES: {
                            NodeIds.GATE: {SettingsJsonKeys.PARAMS: {"thresh": -44.0}}
                        },
                    }
                )
                assert result.m_result.m_is_ok()
                assert SettingsImportConstants.MSG_VERSION_UNPARSABLE in result.m_get_notes()
                assert result.m_get_params(NodeIds.GATE)["thresh"] == -44.0
        except Exception:
            raise
        finally:
            pass

    def test_the_upgrade_of_a_first_version_file_adds_no_report_line(self) -> None:
        """A file without window state is not told that its window state was skipped."""
        try:
            result = self.__m_merge(
                {SettingsJsonKeys.SCHEMA_VERSION: SettingsSchemaConstants.MIN_SCHEMA_VERSION}
            )
            assert result.m_result.m_is_ok()
            assert result.m_get_entries() == []
        except Exception:
            raise
        finally:
            pass

    def test_legacy_version_is_migrated_before_merging(self) -> None:
        """Verify legacy schema payloads migrate before tolerant merge proceeds."""
        try:
            result = self.__m_merge(
                {
                    SettingsJsonKeys.SCHEMA_VERSION: ImportLoaderConstants.LEGACY_SCHEMA_VERSION,
                    SettingsJsonKeys.NODES: {
                        NodeIds.GATE: {SettingsJsonKeys.PARAMS: {"thresh": -33.0}}
                    },
                }
            )
            assert result.m_result.m_is_ok()
            assert any(
                f"v{ImportLoaderConstants.LEGACY_SCHEMA_VERSION}" in note
                for note in result.m_get_notes()
            )
            assert result.m_get_params(NodeIds.GATE)["thresh"] == -33.0
            document = result.m_get_document()
            assert document is not None
            assert NodeIds.COMP in document.m_get_nodes()
        except Exception:
            raise
        finally:
            pass

    def test_an_export_of_the_former_name_is_imported(self) -> None:
        """A file exported as Resonant Audio merges like one of the current name."""
        try:
            result = self.__m_merge(
                {
                    "document_kind": "resonantaudio-settings",
                    "exported_at_iso": "2026-11-01T10:00:00Z",
                    "sections": ["nodes"],
                    SettingsJsonKeys.SCHEMA_VERSION: SettingsSchemaConstants.SCHEMA_V8,
                    SettingsJsonKeys.NODES: {
                        NodeIds.GATE: {SettingsJsonKeys.PARAMS: {"thresh": -33.0}}
                    },
                }
            )
            assert result.m_result.m_is_ok()
            assert result.m_get_params(NodeIds.GATE)["thresh"] == -33.0
            assert result.m_get_count(ImportAction.REJECTED) == 0
            assert "document_kind" in result.m_get_paths(ImportAction.SKIPPED)
        except Exception:
            raise
        finally:
            pass

    def test_out_of_scope_state_and_envelope_metadata_are_skipped(self) -> None:
        """Verify UI window, audition, and export envelope keys are skipped cleanly."""
        try:
            raw = json.loads(json.dumps(self.m_current.m_to_dict()))
            raw[SettingsJsonKeys.UI] = {
                SettingsJsonKeys.WINDOW_WIDTH: 999,
                SettingsJsonKeys.WINDOW_HEIGHT: 555,
            }
            raw[SettingsJsonKeys.GRAPH][SettingsJsonKeys.AUDITION] = {
                SettingsJsonKeys.MODE: "solo",
                SettingsJsonKeys.SELECTED_NODE_IDS: [NodeIds.GATE],
            }
            for key in SettingsImportConstants.ENVELOPE_KEYS:
                raw[key] = "probe"
            result = self.__m_merge(raw)
            document = result.m_get_document()
            assert document is not None
            assert document.m_get_ui().m_get_width() == self.m_current.m_get_ui().m_get_width()
            assert (
                document.m_get_audition().m_to_dict()
                == self.m_current.m_get_audition().m_to_dict()
            )
            skipped = result.m_get_paths(ImportAction.SKIPPED)
            assert ImportReportPaths.UI in skipped
            assert (
                result.m_path(ImportReportPaths.GRAPH, SettingsJsonKeys.AUDITION)
                in skipped
            )
            for key in SettingsImportConstants.ENVELOPE_KEYS:
                assert key in skipped
        except Exception:
            raise
        finally:
            pass

    def test_edges_with_unknown_or_unsafe_endpoints_are_dropped(self) -> None:
        """Verify self-loops, unknown endpoints, and cycle-causing edges reject cleanly."""
        try:
            edges_path = self.m_path_of(
                ImportReportPaths.GRAPH, SettingsJsonKeys.EDGES
            )
            result = self.__m_merge(
                {
                    SettingsJsonKeys.GRAPH: {
                        SettingsJsonKeys.ACTIVE_NODES: ["input", NodeIds.GATE, "output"],
                        SettingsJsonKeys.EDGES: [
                            {"source_id": "input", "target_id": NodeIds.GATE},
                            {"source_id": NodeIds.GATE, "target_id": NodeIds.GATE},
                            {
                                "source_id": NodeIds.GATE,
                                "target_id": ImportLoaderConstants.GHOST_NODE_ID,
                            },
                            {"fromNode": "node-gate", "toNode": "node-output"},
                            {"source_id": "output", "target_id": "input"},
                        ],
                    }
                }
            )
            document = result.m_get_document()
            assert document is not None
            pairs = [
                (edge.m_source_id, edge.m_target_id) for edge in document.m_get_edges()
            ]
            assert ("input", NodeIds.GATE) in pairs
            assert (NodeIds.GATE, "output") in pairs
            assert (NodeIds.GATE, NodeIds.GATE) not in pairs
            assert (NodeIds.GATE, ImportLoaderConstants.GHOST_NODE_ID) not in pairs
            assert ("output", "input") not in pairs
            rejected = result.m_get_paths(ImportAction.REJECTED)
            for index in (1, 2, 4):
                assert f"{edges_path}[{index}]" in rejected
            assert result.m_get_count(ImportAction.REJECTED) == 3
        except Exception:
            raise
        finally:
            pass

    def test_a_repeated_edge_is_reported_as_a_repeat(self) -> None:
        """The report names the second copy of a connection, not a node."""
        try:
            edge = {"source_id": "input", "target_id": "output"}
            result = self.__m_merge(
                {SettingsJsonKeys.GRAPH: {SettingsJsonKeys.EDGES: [edge, dict(edge)]}}
            )
            repeat = self.m_path_of(ImportReportPaths.GRAPH, SettingsJsonKeys.EDGES)
            assert result.m_get_paths(ImportAction.REJECTED) == [f"{repeat}[1]"]
            reason = result.m_get_actions(ImportAction.REJECTED)[0][ImportReportJsonKeys.REASON]
            assert reason == SettingsImportConstants.MSG_EDGE_DUPLICATE
        except Exception:
            raise
        finally:
            pass

    def test_report_entries_shape_truncation_and_no_404_token_leak(self) -> None:
        """Verify report schema, truncation accuracy, and clean HTTP error messages."""
        try:
            result = self.__m_merge(
                {
                    SettingsJsonKeys.NODES: {
                        NodeIds.GATE: {
                            SettingsJsonKeys.PARAMS: {
                                "thresh": ImportLoaderConstants.OUT_OF_RANGE_GATE_THRESH,
                                ImportLoaderConstants.UNKNOWN_PARAM: 1,
                            }
                        }
                    },
                    SettingsJsonKeys.GLOBAL: {
                        SettingsJsonKeys.BUFFER_SIZE: ImportLoaderConstants.OFF_DOMAIN_BUFFER_SIZE
                    },
                }
            )
            payload = result.m_report.m_to_dict()
            assert set(payload.keys()) == {
                ImportReportJsonKeys.SUMMARY,
                ImportReportJsonKeys.NOTES,
                ImportReportJsonKeys.ENTRIES,
            }
            summary = payload[ImportReportJsonKeys.SUMMARY]
            entries = payload[ImportReportJsonKeys.ENTRIES]
            assert isinstance(summary, dict)
            assert isinstance(entries, list)
            assert set(summary.keys()) == {action.value for action in ImportAction}
            action_values = {action.value for action in ImportAction}
            for entry in entries:
                assert isinstance(entry, dict)
                assert set(entry.keys()) == {
                    ImportReportJsonKeys.PATH,
                    ImportReportJsonKeys.ACTION,
                    ImportReportJsonKeys.FROM,
                    ImportReportJsonKeys.TO,
                    ImportReportJsonKeys.REASON,
                }
                assert entry[ImportReportJsonKeys.ACTION] in action_values
            assert sum(int(count) for count in summary.values()) == len(entries)
            assert json.loads(json.dumps(payload)) == payload

            trunc = SettingsImportReport(max_entries=ImportLoaderConstants.TRUNCATION_PROBE_LIMIT)
            for index in range(ImportLoaderConstants.TRUNCATION_PROBE_RECORDS):
                trunc.m_record(
                    f"{ImportReportPaths.NODES}.{NodeIds.GATE}.{index}",
                    ImportAction.APPLIED,
                    1,
                    1,
                    SettingsImportConstants.MSG_APPLIED,
                )
            entries = trunc.m_to_dict()[ImportReportJsonKeys.ENTRIES]
            assert isinstance(entries, list)
            assert len(entries) == ImportLoaderConstants.TRUNCATION_PROBE_LIMIT
            assert trunc.m_get_summary()[ImportAction.APPLIED.value] == (
                ImportLoaderConstants.TRUNCATION_PROBE_RECORDS
            )
            notes = trunc.m_to_dict()[ImportReportJsonKeys.NOTES]
            assert isinstance(notes, list)
            assert any("truncated" in str(note) for note in notes)

            root_bad = self.__m_merge(ImportLoaderConstants.NOT_AN_OBJECT)
            assert root_bad.m_result.m_is_err()
            assert root_bad.m_result.m_get_code() == StatusCode.INVALID_PARAMETER
            assert root_bad.m_get_paths(ImportAction.REJECTED) == [
                ImportReportConstants.ROOT_PATH
            ]
        except Exception:
            raise
        finally:
            pass

    def test_a_long_import_value_is_cut_in_the_report(self) -> None:
        """Verify a huge value of the file is reported only up to the column cap."""
        try:
            long_text = "x" * (ImportReportConstants.MAX_REPORT_VALUE_CHARS * 100)
            result = self.__m_merge(
                {
                    SettingsJsonKeys.NODES: {
                        NodeIds.GATE: {SettingsJsonKeys.PARAMS: {"thresh": long_text}}
                    }
                }
            )
            rejected = result.m_get_actions(ImportAction.REJECTED)
            assert [entry[ImportReportJsonKeys.FROM] for entry in rejected] == [
                long_text[: ImportReportConstants.MAX_REPORT_VALUE_CHARS]
            ]
            assert long_text not in json.dumps(result.m_report.m_to_dict())
        except Exception:
            raise
        finally:
            pass

    def test_a_long_node_id_of_the_file_is_cut_in_the_report(self) -> None:
        """A node or wire of the file that is refused never puts a huge id into the answer."""
        try:
            long_id = "x" * (ImportReportConstants.MAX_REPORT_VALUE_CHARS * 100)
            wire = {GraphJsonKeys.SOURCE_ID: long_id, GraphJsonKeys.TARGET_ID: NodeIds.OUTPUT}
            result = self.__m_merge(
                {
                    SettingsJsonKeys.GRAPH: {
                        SettingsJsonKeys.ACTIVE_NODES: [long_id],
                        SettingsJsonKeys.EDGES: [
                            {"source_id": "input", "target_id": "output"},
                            wire,
                        ],
                    }
                }
            )
            assert len(result.m_get_actions(ImportAction.REJECTED)) == 2
            for entry in result.m_get_actions(ImportAction.REJECTED):
                shown = str(entry[ImportReportJsonKeys.FROM])
                assert len(shown) <= ImportReportConstants.MAX_REPORT_VALUE_CHARS
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("payload", "path", "message"),
        [case[1:] for case in DamagedImportCases.CASES],
        ids=[case[0] for case in DamagedImportCases.CASES],
    )
    def test_a_damaged_part_is_named_and_changes_nothing(
        self, payload: dict[str, object], path: str, message: str
    ) -> None:
        """Verify one broken part is refused with its path and the document stays."""
        try:
            result = self.__m_merge(payload)
            rejected = result.m_get_actions(ImportAction.REJECTED)
            assert [entry[ImportReportJsonKeys.PATH] for entry in rejected] == [path]
            assert str(rejected[0][ImportReportJsonKeys.REASON]).startswith(message)
            document = result.m_get_document()
            assert document is not None
            assert document.m_to_dict() == self.m_current.m_to_dict()
        except Exception:
            raise
        finally:
            pass

    def test_edges_over_the_capacity_are_refused(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Verify the wiring keeps the first edges up to the graph's limit."""
        try:
            limit = 4
            monkeypatch.setattr(GraphConstants, "MAX_EDGES", limit)
            ends = (NodeIds.INPUT, NodeIds.OUTPUT)
            middle = [node_id for node_id in self.m_current.m_get_nodes() if node_id not in ends]
            ordered = [NodeIds.INPUT, *middle, NodeIds.OUTPUT]
            edges = [  # the first wire reaches the output, the others are a side branch
                {"source_id": source, "target_id": target}
                for source, target in [ends, *itertools.pairwise(ordered[:-1])]
            ]
            assert len(edges) > limit
            result = self.__m_merge(
                {SettingsJsonKeys.GRAPH: {"active_nodes": ordered, "edges": edges}}
            )
            document = result.m_get_document()
            assert document is not None
            assert len(document.m_get_edges()) == limit
            rejected = result.m_get_actions(ImportAction.REJECTED)
            assert [entry[ImportReportJsonKeys.REASON] for entry in rejected] == [
                GraphConstants.MSG_MAX_EDGES
            ] * (len(edges) - limit)
        except Exception:
            raise
        finally:
            pass

    def test_a_second_wire_into_an_input_is_refused(self) -> None:
        """The first wire stays; the graph would refuse the whole wiring otherwise."""
        try:
            wires = [("input", "gate"), ("gate", "output"), ("input", "output")]
            edges = [{"source_id": source, "target_id": target} for source, target in wires]
            result = self.__m_merge(
                {
                    SettingsJsonKeys.GRAPH: {
                        "active_nodes": ["input", "gate", "output"],
                        "edges": edges,
                    }
                }
            )
            document = result.m_get_document()
            assert document is not None
            kept = [(e.m_source_id, e.m_target_id) for e in document.m_get_edges()]
            assert kept == wires[:2]
            (rejected,) = result.m_get_actions(ImportAction.REJECTED)
            reason = str(rejected[ImportReportJsonKeys.REASON])
            assert reason.startswith(GraphConstants.MSG_INPUT_TAKEN)
        except Exception:
            raise
        finally:
            pass
