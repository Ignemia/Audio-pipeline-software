"""Unit tests for the tolerant settings import loader matrix and the value-domain drift guard.

Plan: docs/plans/settings_export_import_plan.html (Views S21A-IMP-QA, S21A-EXP-QA). This matrix is
the product decision under test: merge onto CURRENT, clamp continuous numerics to the bound the
owning node publishes, reject discrete and malformed values, skip out-of-scope state, and refuse a
file only when its schema_version is newer than this build.
"""

import json

from src.api.routes import ApiRouteConstants, HttpStatusMapper
from src.audio.engine import BufferSizePreset
from src.config import (
    DefaultSettingsFactory,
    ImportAction,
    ImportFieldDomain,
    ImportFieldKind,
    ImportReportConstants,
    ImportReportJsonKeys,
    SettingsImportConstants,
    SettingsImportReport,
    SettingsJsonKeys,
    SettingsSchemaConstants,
    SettingsValueDomainResolver,
    TolerantSettingsLoader,
    UserSettingsDocument,
)
from src.dsp_core import DspBaseConstants, NodeConfigMode, NodeIds, ServiceResult, StatusCode
from src.dsp_nodes.compressor import CompressorConstants
from src.dsp_nodes.gate import GateConstants, GateDetectMode


class ImportLoaderConstants:
    """Probe values for the merge matrix, named so no case carries a bare literal."""

    FUTURE_SCHEMA_VERSION: int = SettingsSchemaConstants.CURRENT_SCHEMA_VERSION + 1
    LEGACY_SCHEMA_VERSION: int = SettingsSchemaConstants.SCHEMA_V2
    UNPARSABLE_SCHEMA_VERSION: str = "four"
    NEGATIVE_SCHEMA_VERSION: int = -2
    TUNED_GATE_THRESH: float = -46.5
    TUNED_COMP_THRESH: float = -25.5
    CURRENT_GATE_RELEASE: float = 200.0
    OUT_OF_RANGE_GATE_THRESH: float = -121.5
    OUT_OF_RANGE_RATIO: float = 99.0
    OUT_OF_RANGE_SAMPLE_RATE: int = 441000
    OUT_OF_RANGE_COORD_X: float = 990000.0
    OFF_DOMAIN_BUFFER_SIZE: int = 96
    OFF_DOMAIN_MODE: str = "expert"
    OFF_DOMAIN_TIER: str = "quantum"
    OFF_DOMAIN_DETECT_MODE: str = "Peakk"
    IN_DOMAIN_RELEASE_MS: float = 250.0
    UNKNOWN_NODE_ID: str = "phones"
    GHOST_NODE_ID: str = "ghost"
    UNKNOWN_PARAM: str = "bass"
    ADV_MODE_TEXT: str = "ADV"
    PEAK_MODE_TEXT: str = "peak"
    NON_FINITE_TEXT: str = "NaN"
    NOT_A_LIST: str = "not-a-list"
    NOT_AN_OBJECT: int = 7
    TRUNCATION_PROBE_LIMIT: int = 4
    TRUNCATION_PROBE_RECORDS: int = 8


class LoaderProbe:
    """Runs the tolerant loader for one payload against one baseline document."""

    def __init__(self, current: UserSettingsDocument, payload: object) -> None:
        self.current = current
        self.report = SettingsImportReport()
        self.result = TolerantSettingsLoader().m_load(payload, current, self.report)

    def get_document(self) -> UserSettingsDocument | None:
        """Return the merged document, or None when the file was refused outright."""
        return self.result.m_get_data()

    def get_params(self, node_id: str) -> dict[str, object]:
        """Return the merged parameter dictionary of one node."""
        document = self.get_document()
        assert document is not None
        return document.m_get_nodes()[node_id].m_get_params()

    def get_actions(self, action: ImportAction) -> list[dict[str, object]]:
        """Return serialized entries carrying one disposition."""
        return [
            entry.m_to_dict()
            for entry in self.report.m_get_entries()
            if entry.m_get_action() == action
        ]

    def get_paths(self, action: ImportAction) -> list[str]:
        """Return the reported paths carrying one disposition."""
        return [str(entry[ImportReportJsonKeys.PATH]) for entry in self.get_actions(action)]

    def get_count(self, action: ImportAction) -> int:
        """Return the summary count for one disposition."""
        return self.report.m_get_summary()[action.value]

    def path(self, *segments: str) -> str:
        """Join report path segments with the catalog separator."""
        return SettingsImportConstants.PATH_SEPARATOR.join(segments)


class TestTolerantImportMergeMatrix:
    """Merge, clamp, reject, skip and refuse exactly as the 21-001A decisions require."""

    def setup_method(self) -> None:
        baseline = DefaultSettingsFactory.s_CreateDefaultDocument()
        nodes = baseline.m_get_nodes()
        tuned_comp = nodes[NodeIds.COMP].m_with_updates(
            params={"thresh": ImportLoaderConstants.TUNED_COMP_THRESH}
        )
        self.current = baseline.m_with_updates(nodes={**nodes, NodeIds.COMP: tuned_comp})

    def _merge(self, payload: object) -> LoaderProbe:
        return LoaderProbe(self.current, payload)

    def _gate_params_path(self, key: str) -> str:
        return self.path_of(
            SettingsImportConstants.PATH_NODES,
            NodeIds.GATE,
            SettingsJsonKeys.PARAMS,
            key,
        )

    def test_partial_nodes_merge_keeps_current_values(self) -> None:
        result = self._merge(
            {
                SettingsJsonKeys.NODES: {
                    NodeIds.GATE: {
                        SettingsJsonKeys.PARAMS: {
                            "thresh": ImportLoaderConstants.TUNED_GATE_THRESH
                        }
                    }
                }
            }
        )
        assert result.result.m_is_ok()
        assert result.get_params(NodeIds.GATE)["thresh"] == (
            ImportLoaderConstants.TUNED_GATE_THRESH
        )
        # The compressor keeps the value the user tuned yesterday, not the factory default.
        document = result.get_document()
        assert document is not None
        assert document.m_get_nodes()[NodeIds.COMP].m_get_params()["thresh"] == (
            ImportLoaderConstants.TUNED_COMP_THRESH
        )
        assert result.get_params(NodeIds.GATE)["release"] == (
            ImportLoaderConstants.CURRENT_GATE_RELEASE
        )
        assert result.get_count(ImportAction.APPLIED) == 1
        assert result.get_count(ImportAction.REJECTED) == 0

    def test_empty_file_keeps_the_current_document(self) -> None:
        result = self._merge({})
        document = result.get_document()
        assert document is not None
        assert document.m_get_edges() == result.current.m_get_edges()
        assert document.m_get_active_nodes() == result.current.m_get_active_nodes()
        assert document.m_get_global_settings().m_to_dict() == (
            result.current.m_get_global_settings().m_to_dict()
        )
        assert document.m_get_nodes()[NodeIds.COMP].m_get_params()["thresh"] == (
            ImportLoaderConstants.TUNED_COMP_THRESH
        )
        assert result.report.m_is_empty()
        assert result.report.m_get_total() == 0
        # A file with no version stamp still gets the best-effort note, never an error.
        assert SettingsImportConstants.MSG_VERSION_ABSENT in result.report.m_get_notes()
        assert result.get_paths(ImportAction.REJECTED) == []

    def test_empty_report_serializes_with_a_fallback_note(self) -> None:
        report = SettingsImportReport()
        payload = report.m_to_dict()
        summary = payload[ImportReportJsonKeys.SUMMARY]
        notes = payload[ImportReportJsonKeys.NOTES]
        assert isinstance(summary, dict)
        assert isinstance(notes, list)
        assert summary == {action.value: 0 for action in ImportAction}
        assert ImportReportConstants.EMPTY_SUMMARY_NOTE in notes

    def test_unknown_node_id_is_rejected_not_created(self) -> None:
        result = self._merge(
            {
                SettingsJsonKeys.NODES: {
                    ImportLoaderConstants.UNKNOWN_NODE_ID: {
                        SettingsJsonKeys.PARAMS: {"thresh": -40.0}
                    }
                }
            }
        )
        document = result.get_document()
        assert document is not None
        assert ImportLoaderConstants.UNKNOWN_NODE_ID not in document.m_get_nodes()
        rejected_path = result.path(
            SettingsImportConstants.PATH_NODES, ImportLoaderConstants.UNKNOWN_NODE_ID
        )
        assert result.get_paths(ImportAction.REJECTED) == [rejected_path]
        reason = result.get_actions(ImportAction.REJECTED)[0][ImportReportJsonKeys.REASON]
        assert str(reason).startswith(SettingsImportConstants.MSG_NODE_UNRECOGNISED)

    def test_unknown_param_is_rejected_while_valid_siblings_apply(self) -> None:
        result = self._merge(
            {
                SettingsJsonKeys.NODES: {
                    NodeIds.GATE: {
                        SettingsJsonKeys.PARAMS: {
                            ImportLoaderConstants.UNKNOWN_PARAM: 3,
                            "thresh": ImportLoaderConstants.TUNED_GATE_THRESH,
                        }
                    }
                }
            }
        )
        assert result.get_params(NodeIds.GATE)["thresh"] == (
            ImportLoaderConstants.TUNED_GATE_THRESH
        )
        assert ImportLoaderConstants.UNKNOWN_PARAM not in result.get_params(NodeIds.GATE)
        assert self._gate_params_path(ImportLoaderConstants.UNKNOWN_PARAM) in result.get_paths(
            ImportAction.REJECTED
        )
        assert result.get_count(ImportAction.REJECTED) == 1

    def test_out_of_range_numerics_are_clamped_to_the_owning_bound(self) -> None:
        gate_dom = DefaultSettingsFactory.s_ToDomNodeId(NodeIds.GATE)
        result = self._merge(
            {
                SettingsJsonKeys.NODES: {
                    NodeIds.GATE: {
                        SettingsJsonKeys.PARAMS: {
                            "thresh": ImportLoaderConstants.OUT_OF_RANGE_GATE_THRESH
                        }
                    },
                    NodeIds.COMP: {
                        SettingsJsonKeys.PARAMS: {
                            "ratio": ImportLoaderConstants.OUT_OF_RANGE_RATIO
                        }
                    },
                },
                SettingsJsonKeys.GLOBAL: {
                    SettingsJsonKeys.SAMPLE_RATE: ImportLoaderConstants.OUT_OF_RANGE_SAMPLE_RATE
                },
                SettingsJsonKeys.LAYOUT: {
                    SettingsJsonKeys.NODE_POSITIONS: {
                        gate_dom: {
                            SettingsJsonKeys.X: ImportLoaderConstants.OUT_OF_RANGE_COORD_X,
                            SettingsJsonKeys.Y: SettingsSchemaConstants.V2_GATE_DEFAULT_Y,
                        }
                    }
                },
            }
        )
        document = result.get_document()
        assert document is not None
        assert result.get_params(NodeIds.GATE)["thresh"] == GateConstants.MIN_THRESH_DB
        assert result.get_params(NodeIds.COMP)["ratio"] == CompressorConstants.MAX_RATIO
        assert document.m_get_global_settings().m_get_sample_rate() == (
            DspBaseConstants.MAX_SAMPLE_RATE
        )
        assert document.m_get_node_positions()[gate_dom].m_get_x() == (
            SettingsSchemaConstants.MAX_NODE_POS_COORD
        )
        assert result.get_count(ImportAction.CLAMPED) == 4
        clamped = result.get_actions(ImportAction.CLAMPED)
        assert all(entry[ImportReportJsonKeys.FROM] is not None for entry in clamped)
        assert all(entry[ImportReportJsonKeys.TO] is not None for entry in clamped)

    def test_discrete_domains_reject_instead_of_snapping(self) -> None:
        result = self._merge(
            {
                SettingsJsonKeys.GLOBAL: {
                    SettingsJsonKeys.BUFFER_SIZE: ImportLoaderConstants.OFF_DOMAIN_BUFFER_SIZE,
                    SettingsJsonKeys.APP_MODE: ImportLoaderConstants.OFF_DOMAIN_MODE,
                    SettingsJsonKeys.HARDWARE_TIER: ImportLoaderConstants.OFF_DOMAIN_TIER,
                },
                SettingsJsonKeys.NODES: {
                    NodeIds.GATE: {
                        SettingsJsonKeys.PARAMS: {
                            "detectMode": ImportLoaderConstants.OFF_DOMAIN_DETECT_MODE
                        }
                    }
                },
            }
        )
        document = result.get_document()
        assert document is not None
        assert document.m_get_global_settings().m_get_buffer_size() == (
            result.current.m_get_global_settings().m_get_buffer_size()
        )
        assert document.m_get_global_settings().m_get_app_mode() == (
            result.current.m_get_global_settings().m_get_app_mode()
        )
        assert result.get_params(NodeIds.GATE)["detectMode"] == GateDetectMode.RMS.value
        assert result.get_count(ImportAction.REJECTED) == 4
        assert result.get_count(ImportAction.CLAMPED) == 0

    def test_supported_discrete_values_apply_after_canonicalization(self) -> None:
        result = self._merge(
            {
                SettingsJsonKeys.GLOBAL: {
                    SettingsJsonKeys.BUFFER_SIZE: str(BufferSizePreset.ULTRA_LOW.value),
                    SettingsJsonKeys.APP_MODE: ImportLoaderConstants.ADV_MODE_TEXT,
                },
                SettingsJsonKeys.NODES: {
                    NodeIds.GATE: {
                        SettingsJsonKeys.PARAMS: {
                            "detectMode": ImportLoaderConstants.PEAK_MODE_TEXT
                        }
                    }
                },
            }
        )
        document = result.get_document()
        assert document is not None
        assert document.m_get_global_settings().m_get_buffer_size() == BufferSizePreset.ULTRA_LOW
        assert document.m_get_global_settings().m_get_app_mode() == NodeConfigMode.ADVANCED
        assert result.get_params(NodeIds.GATE)["detectMode"] == GateDetectMode.PEAK.value
        assert result.get_count(ImportAction.REJECTED) == 0

    def test_bad_types_are_rejected_per_field(self) -> None:
        result = self._merge(
            {
                SettingsJsonKeys.NODES: {
                    NodeIds.GATE: {
                        SettingsJsonKeys.ENABLED: ImportLoaderConstants.OFF_DOMAIN_MODE,
                        SettingsJsonKeys.PARAMS: {
                            "thresh": ImportLoaderConstants.OFF_DOMAIN_MODE,
                            "attack": {"nested": 1},
                            "hold": [5],
                            "release": ImportLoaderConstants.IN_DOMAIN_RELEASE_MS,
                        },
                    }
                },
                SettingsJsonKeys.GRAPH: {SettingsJsonKeys.EDGES: ImportLoaderConstants.NOT_A_LIST},
                SettingsJsonKeys.LAYOUT: {
                    SettingsJsonKeys.NODE_POSITIONS: [
                        DefaultSettingsFactory.s_ToDomNodeId(NodeIds.GATE)
                    ]
                },
            }
        )
        document = result.get_document()
        assert document is not None
        assert document.m_get_nodes()[NodeIds.GATE].m_is_enabled() is True
        assert result.get_params(NodeIds.GATE)["thresh"] == GateConstants.DEFAULT_THRESH_DB
        assert result.get_params(NodeIds.GATE)["release"] == (
            ImportLoaderConstants.IN_DOMAIN_RELEASE_MS
        )
        assert result.get_count(ImportAction.REJECTED) == 6
        assert document.m_get_edges() == result.current.m_get_edges()

    def test_boolean_is_not_accepted_as_a_number(self) -> None:
        result = self._merge(
            {
                SettingsJsonKeys.NODES: {
                    NodeIds.GATE: {SettingsJsonKeys.PARAMS: {"thresh": True}}
                }
            }
        )
        assert result.get_params(NodeIds.GATE)["thresh"] == GateConstants.DEFAULT_THRESH_DB
        assert result.get_paths(ImportAction.REJECTED) == [self._gate_params_path("thresh")]

    def test_non_finite_numbers_are_refused(self) -> None:
        result = self._merge(
            {
                SettingsJsonKeys.NODES: {
                    NodeIds.GATE: {
                        SettingsJsonKeys.PARAMS: {
                            "thresh": ImportLoaderConstants.NON_FINITE_TEXT,
                            "hold": float("nan"),
                        }
                    }
                }
            }
        )
        assert result.get_paths(ImportAction.REJECTED) == [
            self._gate_params_path("thresh"),
            self._gate_params_path("hold"),
        ]
        assert result.get_params(NodeIds.GATE)["thresh"] == GateConstants.DEFAULT_THRESH_DB

    def test_future_schema_version_refuses_the_whole_file(self) -> None:
        result = self._merge(
            {
                SettingsJsonKeys.SCHEMA_VERSION: ImportLoaderConstants.FUTURE_SCHEMA_VERSION,
                SettingsJsonKeys.NODES: {
                    NodeIds.GATE: {SettingsJsonKeys.PARAMS: {"thresh": -5.0}}
                },
            }
        )
        assert result.result.m_is_err()
        assert result.result.m_get_code() == StatusCode.INVALID_PARAMETER
        assert result.get_document() is None
        assert result.get_paths(ImportAction.REJECTED) == [SettingsJsonKeys.SCHEMA_VERSION]
        as_response: ServiceResult[dict[str, object]] = ServiceResult.s_Err(
            result.result.m_get_message(),
            code=result.result.m_get_code(),
            data={},
        )
        assert HttpStatusMapper.map_status(as_response) == ApiRouteConstants.HTTP_BAD_REQUEST

    def test_missing_schema_version_is_best_effort_with_note(self) -> None:
        result = self._merge(
            {
                SettingsJsonKeys.NODES: {
                    NodeIds.GATE: {SettingsJsonKeys.PARAMS: {"thresh": -44.0}}
                }
            }
        )
        assert result.result.m_is_ok()
        assert SettingsImportConstants.MSG_VERSION_ABSENT in result.report.m_get_notes()
        assert result.get_params(NodeIds.GATE)["thresh"] == -44.0

    def test_unparsable_schema_version_is_best_effort_with_note(self) -> None:
        for raw_version in (
            ImportLoaderConstants.UNPARSABLE_SCHEMA_VERSION,
            ImportLoaderConstants.NEGATIVE_SCHEMA_VERSION,
        ):
            result = self._merge(
                {
                    SettingsJsonKeys.SCHEMA_VERSION: raw_version,
                    SettingsJsonKeys.NODES: {
                        NodeIds.GATE: {SettingsJsonKeys.PARAMS: {"thresh": -44.0}}
                    },
                }
            )
            assert result.result.m_is_ok()
            assert SettingsImportConstants.MSG_VERSION_UNPARSABLE in result.report.m_get_notes()
            assert result.get_params(NodeIds.GATE)["thresh"] == -44.0

    def test_legacy_version_is_migrated_before_merging(self) -> None:
        result = self._merge(
            {
                SettingsJsonKeys.SCHEMA_VERSION: ImportLoaderConstants.LEGACY_SCHEMA_VERSION,
                SettingsJsonKeys.NODES: {
                    NodeIds.GATE: {SettingsJsonKeys.PARAMS: {"thresh": -33.0}}
                },
            }
        )
        assert result.result.m_is_ok()
        assert any(
            f"v{ImportLoaderConstants.LEGACY_SCHEMA_VERSION}" in note
            for note in result.report.m_get_notes()
        )
        assert result.get_params(NodeIds.GATE)["thresh"] == -33.0
        document = result.get_document()
        assert document is not None
        assert NodeIds.COMP in document.m_get_nodes()

    def test_out_of_scope_state_is_skipped(self) -> None:
        raw = json.loads(json.dumps(self.current.m_to_dict()))
        raw[SettingsJsonKeys.UI] = {
            SettingsJsonKeys.WINDOW_WIDTH: 999,
            SettingsJsonKeys.WINDOW_HEIGHT: 555,
        }
        raw[SettingsJsonKeys.GRAPH][SettingsJsonKeys.AUDITION] = {
            SettingsJsonKeys.MODE: "solo",
            SettingsJsonKeys.SELECTED_NODE_IDS: [NodeIds.GATE],
        }
        result = self._merge(raw)
        document = result.get_document()
        assert document is not None
        assert document.m_get_ui().m_get_width() == self.current.m_get_ui().m_get_width()
        assert (
            document.m_get_audition().m_to_dict() == self.current.m_get_audition().m_to_dict()
        )
        skipped = result.get_paths(ImportAction.SKIPPED)
        assert SettingsImportConstants.PATH_UI in skipped
        assert result.path(
            SettingsImportConstants.PATH_GRAPH, SettingsJsonKeys.AUDITION
        ) in skipped

    def test_export_envelope_metadata_is_skipped(self) -> None:
        raw = json.loads(json.dumps(self.current.m_to_dict()))
        for key in SettingsImportConstants.ENVELOPE_KEYS:
            raw[key] = "probe"
        result = self._merge(raw)
        assert result.result.m_is_ok()
        skipped = result.get_paths(ImportAction.SKIPPED)
        for key in SettingsImportConstants.ENVELOPE_KEYS:
            assert key in skipped

    def test_edges_with_unknown_or_unsafe_endpoints_are_dropped(self) -> None:
        edges_path = self.path_of(SettingsImportConstants.PATH_GRAPH, SettingsJsonKeys.EDGES)
        result = self._merge(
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
                        {"source_id": "output", "target_id": "input"},
                        {"fromNode": "node-input", "toNode": "node-output"},
                    ],
                }
            }
        )
        document = result.get_document()
        assert document is not None
        pairs = [
            (edge.m_get_source_id(), edge.m_get_target_id()) for edge in document.m_get_edges()
        ]
        assert ("input", NodeIds.GATE) in pairs
        assert ("output", "input") in pairs
        assert (NodeIds.GATE, NodeIds.GATE) not in pairs
        assert (NodeIds.GATE, ImportLoaderConstants.GHOST_NODE_ID) not in pairs
        assert ("input", "output") not in pairs
        rejected = result.get_paths(ImportAction.REJECTED)
        for index in (1, 2, 4):
            assert f"{edges_path}[{index}]" in rejected
        assert result.get_count(ImportAction.REJECTED) == 3

    def test_report_entries_have_the_contracted_shape(self) -> None:
        result = self._merge(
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
        payload = result.report.m_to_dict()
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

    def test_report_truncates_but_still_counts_every_decision(self) -> None:
        report = SettingsImportReport(max_entries=ImportLoaderConstants.TRUNCATION_PROBE_LIMIT)
        for index in range(ImportLoaderConstants.TRUNCATION_PROBE_RECORDS):
            report.m_record(
                f"{SettingsImportConstants.PATH_NODES}.{NodeIds.GATE}.{index}",
                ImportAction.APPLIED,
                1,
                1,
                SettingsImportConstants.MSG_APPLIED,
            )
        assert len(report.m_get_entries()) == ImportLoaderConstants.TRUNCATION_PROBE_LIMIT
        assert report.m_get_summary()[ImportAction.APPLIED.value] == (
            ImportLoaderConstants.TRUNCATION_PROBE_RECORDS
        )
        notes = report.m_to_dict()[ImportReportJsonKeys.NOTES]
        assert isinstance(notes, list)
        assert any("truncated" in str(note) for note in notes)

    def test_reasons_never_leak_the_http_404_sniff_token(self) -> None:
        result = self._merge(
            {
                SettingsJsonKeys.NODES: {
                    ImportLoaderConstants.UNKNOWN_NODE_ID: {
                        SettingsJsonKeys.PARAMS: {"thresh": -40.0}
                    },
                    NodeIds.GATE: {
                        SettingsJsonKeys.PARAMS: {ImportLoaderConstants.UNKNOWN_PARAM: 1}
                    },
                },
                SettingsJsonKeys.GLOBAL: {"unknown": 1},
                SettingsJsonKeys.GRAPH: {
                    SettingsJsonKeys.EDGES: [
                        {
                            "source_id": "input",
                            "target_id": ImportLoaderConstants.GHOST_NODE_ID,
                        }
                    ]
                },
            }
        )
        for entry in result.report.m_get_entries():
            assert ApiRouteConstants.NOT_FOUND_TOKEN not in entry.m_get_reason().lower()
        assert ApiRouteConstants.NOT_FOUND_TOKEN not in result.result.m_get_message().lower()
        for message in (
            SettingsImportConstants.MSG_VERSION_FUTURE,
            SettingsImportConstants.MSG_NODE_UNRECOGNISED,
            SettingsImportConstants.MSG_EDGE_NODE_UNKNOWN,
            SettingsImportConstants.MSG_UNKNOWN_KEY,
            SettingsImportConstants.MSG_IMPORT_OK,
            SettingsImportConstants.MSG_LIVE_REJECTED,
            SettingsImportConstants.MSG_PERSIST_FAILED,
        ):
            assert ApiRouteConstants.NOT_FOUND_TOKEN not in message.lower()

    def test_root_must_be_an_object(self) -> None:
        result = self._merge(ImportLoaderConstants.NOT_AN_OBJECT)
        assert result.result.m_is_err()
        assert result.result.m_get_code() == StatusCode.INVALID_PARAMETER
        assert result.get_paths(ImportAction.REJECTED) == [ImportReportConstants.ROOT_PATH]

    def path_of(self, *segments: str) -> str:
        """Join report path segments with the catalog separator."""
        return SettingsImportConstants.PATH_SEPARATOR.join(segments)


class TestSettingsValueDomainResolver:
    """Every DEFAULT_NODE_PARAMS key resolves, so no importable value is an unclamped hole."""

    def setup_method(self) -> None:
        self.resolver = SettingsValueDomainResolver()

    def test_every_default_node_param_resolves_to_a_domain(self) -> None:
        expected = frozenset(
            f"{node_id}.{key}"
            for node_id, params in DefaultSettingsFactory.DEFAULT_NODE_PARAMS.items()
            for key in params
        )
        assert self.resolver.m_get_covered_node_keys() == expected
        uncovered = [
            f"{node_id}.{key}"
            for node_id, params in DefaultSettingsFactory.DEFAULT_NODE_PARAMS.items()
            for key in params
            if self.resolver.m_resolve_node_field(node_id, key) is None
        ]
        assert uncovered == []

    def test_implemented_nodes_publish_their_own_bounds(self) -> None:
        assert self.resolver.m_get_owned_node_ids() == frozenset(
            {
                NodeIds.INPUT,
                NodeIds.AEC,
                NodeIds.GATE,
                NodeIds.COMP,
                NodeIds.LIMITER,
                NodeIds.OUTPUT,
            }
        )
        gate_thresh = self.resolver.m_resolve_node_field(NodeIds.GATE, "thresh")
        assert gate_thresh is not None
        assert gate_thresh.m_get_kind() == ImportFieldKind.FLOAT_RANGE
        assert gate_thresh.m_get_bounds() == (
            GateConstants.MIN_THRESH_DB,
            GateConstants.MAX_THRESH_DB,
        )
        comp_ratio = self.resolver.m_resolve_node_field(NodeIds.COMP, "ratio")
        assert comp_ratio is not None
        assert comp_ratio.m_get_bounds() == (
            CompressorConstants.MIN_RATIO,
            CompressorConstants.MAX_RATIO,
        )
        limiter_ceiling = self.resolver.m_resolve_node_field(NodeIds.LIMITER, "ceiling")
        assert limiter_ceiling is not None
        assert limiter_ceiling.m_get_bounds() == (
            -12.0,
            0.0,
        )

    def test_stub_node_params_are_type_checked_without_invented_bounds(self) -> None:
        denoise_model = self.resolver.m_resolve_node_field(NodeIds.DENOISE, "model")
        assert denoise_model is not None
        assert denoise_model.m_get_kind() == ImportFieldKind.STRING
        assert denoise_model.m_get_bounds() is None
        eq_gains = self.resolver.m_resolve_node_field(NodeIds.EQ, "gains")
        assert eq_gains is not None
        assert eq_gains.m_get_kind() == ImportFieldKind.NUMBER_LIST
        assert eq_gains.m_parse([-14.0, 1]) == [-14.0, 1.0]
        assert eq_gains.m_parse("nope") is None

    def test_global_and_control_domains_are_discrete_where_required(self) -> None:
        buffer_size = self.resolver.m_resolve_global_field(SettingsJsonKeys.BUFFER_SIZE)
        assert buffer_size is not None
        assert buffer_size.m_is_discrete()
        assert buffer_size.m_parse(str(BufferSizePreset.STABLE.value)) == (
            BufferSizePreset.STABLE.value
        )
        assert buffer_size.m_parse(ImportLoaderConstants.OFF_DOMAIN_BUFFER_SIZE) is None
        sample_rate = self.resolver.m_resolve_global_field(SettingsJsonKeys.SAMPLE_RATE)
        assert sample_rate is not None
        assert sample_rate.m_get_bounds() == (
            float(DspBaseConstants.MIN_SAMPLE_RATE),
            float(DspBaseConstants.MAX_SAMPLE_RATE),
        )
        preset = self.resolver.m_resolve_node_control(SettingsJsonKeys.ACTIVE_PRESET)
        assert preset is not None and preset.m_allows_null()
        enabled = self.resolver.m_resolve_node_control(SettingsJsonKeys.ENABLED)
        assert enabled is not None and enabled.m_parse("true") is None
        position = self.resolver.m_resolve_position_field(SettingsJsonKeys.X)
        assert position is not None
        assert position.m_clamp(ImportLoaderConstants.OUT_OF_RANGE_COORD_X) == (
            SettingsSchemaConstants.MAX_NODE_POS_COORD
        )
        assert self.resolver.m_resolve_position_field("z") is None
        assert (
            self.resolver.m_resolve_node_field(
                NodeIds.GATE, ImportLoaderConstants.UNKNOWN_PARAM
            )
            is None
        )
        assert self.resolver.m_resolve_node_field(
            ImportLoaderConstants.UNKNOWN_NODE_ID, "thresh"
        ) is None

    def test_domain_helpers_reject_bool_nan_and_empty_lists(self) -> None:
        numeric = ImportFieldDomain.s_FloatRange(-10.0, 10.0)
        assert numeric.m_parse(True) is None
        assert numeric.m_parse(float("nan")) is None
        assert numeric.m_parse(float("inf")) is None
        assert numeric.m_clamp(numeric.m_parse("-40")) == -10.0
        assert numeric.m_describe_bounds() == "[-10.0, 10.0]"
        assert numeric.m_describe_expected_type() == "Expected a finite number"
        assert ImportFieldDomain.s_NumberList().m_parse([]) is None
        assert ImportFieldDomain.s_FromDefaultValue(None) is None
