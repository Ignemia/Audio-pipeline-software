"""Unit tests for the tolerant settings import loader merge, clamping, and type matrix."""

from src.audio import BufferSizePreset
from src.common import NodeIdNormalizer
from src.config import (
    DefaultSettingsFactory,
    ImportAction,
    ImportReportJsonKeys,
    ReportValueFormatter,
    SettingsImportConstants,
    SettingsImportReport,
    SettingsJsonKeys,
    SettingsSchemaConstants,
    UserSettingsDocument,
)
from src.config.canvas_layout_constants import CanvasLayoutConstants
from src.config.import_report_paths import ImportReportPaths
from src.dsp_core import NodeConfigMode, NodeIds
from src.dsp_math import LevelDetectMode
from src.dsp_nodes.compressor import CompressorConstants
from src.dsp_nodes.gate import GateConstants
from tests.support.import_loader_constants import ImportLoaderConstants
from tests.support.loader_probe import LoaderProbe


class TestTolerantImportMergeMatrix:
    """Merge, clamp, reject, and canonicalize fields per 21-001A tolerance matrix."""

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

    def __m_gate_params_path(self, key: str) -> str:
        """Build dotted report path for a NoiseGate parameter key."""
        try:
            return self.m_path_of(
                ImportReportPaths.NODES,
                NodeIds.GATE,
                SettingsJsonKeys.PARAMS,
                key,
            )
        except Exception:
            raise
        finally:
            pass

    def test_partial_nodes_merge_keeps_current_values(self) -> None:
        """Verify partial node updates keep untouched node parameters intact."""
        try:
            result = self.__m_merge(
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
            assert result.m_result.m_is_ok()
            assert result.m_get_params(NodeIds.GATE)["thresh"] == (
                ImportLoaderConstants.TUNED_GATE_THRESH
            )
            document = result.m_get_document()
            assert document is not None
            assert document.m_get_nodes()[NodeIds.COMP].m_get_params()["thresh"] == (
                ImportLoaderConstants.TUNED_COMP_THRESH
            )
            assert result.m_get_params(NodeIds.GATE)["release"] == (
                ImportLoaderConstants.CURRENT_GATE_RELEASE
            )
            assert result.m_get_count(ImportAction.APPLIED) == 1
            assert result.m_get_count(ImportAction.REJECTED) == 0
        except Exception:
            raise
        finally:
            pass

    def test_empty_file_keeps_the_current_document(self) -> None:
        """Verify empty object preserves current configuration and records absent-version note."""
        try:
            result = self.__m_merge({})
            document = result.m_get_document()
            assert document is not None
            assert document.m_get_edges() == result.m_current.m_get_edges()
            assert document.m_get_active_nodes() == result.m_current.m_get_active_nodes()
            assert document.m_get_global_settings().m_to_dict() == (
                result.m_current.m_get_global_settings().m_to_dict()
            )
            assert document.m_get_nodes()[NodeIds.COMP].m_get_params()["thresh"] == (
                ImportLoaderConstants.TUNED_COMP_THRESH
            )
            assert result.m_get_entries() == []
            assert not any(result.m_report.m_get_summary().values())
            assert SettingsImportConstants.MSG_VERSION_ABSENT in result.m_get_notes()
            assert result.m_get_paths(ImportAction.REJECTED) == []
        except Exception:
            raise
        finally:
            pass

    def test_empty_report_serializes_without_a_note_of_its_own(self) -> None:
        """An empty report has zero counts; only the import service says nothing was imported."""
        try:
            report = SettingsImportReport()
            payload = report.m_to_dict()
            summary = payload[ImportReportJsonKeys.SUMMARY]
            notes = payload[ImportReportJsonKeys.NOTES]
            assert isinstance(summary, dict)
            assert isinstance(notes, list)
            assert summary == {action.value: 0 for action in ImportAction}
            assert notes == []
        except Exception:
            raise
        finally:
            pass

    def test_unknown_node_id_is_rejected_not_created(self) -> None:
        """Verify unknown node entries are rejected without adding spurious nodes."""
        try:
            result = self.__m_merge(
                {
                    SettingsJsonKeys.NODES: {
                        ImportLoaderConstants.UNKNOWN_NODE_ID: {
                            SettingsJsonKeys.PARAMS: {"thresh": -40.0}
                        }
                    }
                }
            )
            document = result.m_get_document()
            assert document is not None
            assert ImportLoaderConstants.UNKNOWN_NODE_ID not in document.m_get_nodes()
            rejected_path = result.m_path(
                ImportReportPaths.NODES, ImportLoaderConstants.UNKNOWN_NODE_ID
            )
            assert result.m_get_paths(ImportAction.REJECTED) == [rejected_path]
            reason = result.m_get_actions(ImportAction.REJECTED)[0][ImportReportJsonKeys.REASON]
            assert str(reason).startswith(SettingsImportConstants.MSG_NODE_UNRECOGNISED)
        except Exception:
            raise
        finally:
            pass

    def test_unknown_param_is_rejected_while_valid_siblings_apply(self) -> None:
        """Verify invalid parameter keys fail individually while sibling keys apply."""
        try:
            result = self.__m_merge(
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
            assert result.m_get_params(NodeIds.GATE)["thresh"] == (
                ImportLoaderConstants.TUNED_GATE_THRESH
            )
            assert ImportLoaderConstants.UNKNOWN_PARAM not in result.m_get_params(NodeIds.GATE)
            assert (
                self.__m_gate_params_path(ImportLoaderConstants.UNKNOWN_PARAM)
                in result.m_get_paths(ImportAction.REJECTED)
            )
            assert result.m_get_count(ImportAction.REJECTED) == 1
        except Exception:
            raise
        finally:
            pass

    def test_out_of_range_numerics_are_clamped_to_the_owning_bound(self) -> None:
        """Verify out-of-range numeric fields clamp to owning bounds and log CLAMPED actions."""
        try:
            gate_dom = NodeIdNormalizer.s_ToDomNodeId(NodeIds.GATE)
            _, gate_y = CanvasLayoutConstants.LEGACY_GATE_PLACE
            result = self.__m_merge(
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
                                SettingsJsonKeys.Y: gate_y,
                            }
                        }
                    },
                }
            )
            document = result.m_get_document()
            assert document is not None
            assert result.m_get_params(NodeIds.GATE)["thresh"] == GateConstants.MIN_THRESH_DB
            assert result.m_get_params(NodeIds.COMP)["ratio"] == CompressorConstants.MAX_RATIO
            assert document.m_get_global_settings().m_get_sample_rate() == (
                SettingsSchemaConstants.INTERNAL_SAMPLE_RATE
            )
            assert document.m_get_node_positions()[gate_dom].m_get_x() == (
                SettingsSchemaConstants.MAX_NODE_POS_COORD
            )
            assert result.m_get_count(ImportAction.CLAMPED) == 4
            clamped = result.m_get_actions(ImportAction.CLAMPED)
            assert all(entry[ImportReportJsonKeys.FROM] is not None for entry in clamped)
            assert all(entry[ImportReportJsonKeys.TO] is not None for entry in clamped)
        except Exception:
            raise
        finally:
            pass

    def test_discrete_domains_reject_instead_of_snapping(self) -> None:
        """Verify off-domain discrete fields reject without snapping to closest choice."""
        try:
            result = self.__m_merge(
                {
                    SettingsJsonKeys.GLOBAL: {
                        SettingsJsonKeys.BUFFER_SIZE: ImportLoaderConstants.OFF_DOMAIN_BUFFER_SIZE,
                        SettingsJsonKeys.APP_MODE: ImportLoaderConstants.OFF_DOMAIN_MODE,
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
            document = result.m_get_document()
            assert document is not None
            assert document.m_get_global_settings().m_get_buffer_size() == (
                result.m_current.m_get_global_settings().m_get_buffer_size()
            )
            assert document.m_get_global_settings().m_get_app_mode() == (
                result.m_current.m_get_global_settings().m_get_app_mode()
            )
            assert result.m_get_params(NodeIds.GATE)["detectMode"] == LevelDetectMode.RMS.value
            assert result.m_get_count(ImportAction.REJECTED) == 3
            assert result.m_get_count(ImportAction.CLAMPED) == 0
        except Exception:
            raise
        finally:
            pass

    def test_supported_discrete_values_apply_after_canonicalization(self) -> None:
        """Verify string-encoded ints and canonicalizable discrete tokens apply cleanly."""
        try:
            result = self.__m_merge(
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
            document = result.m_get_document()
            assert document is not None
            assert (
                document.m_get_global_settings().m_get_buffer_size()
                == BufferSizePreset.ULTRA_LOW
            )
            assert document.m_get_global_settings().m_get_app_mode() == NodeConfigMode.ADVANCED
            assert result.m_get_params(NodeIds.GATE)["detectMode"] == LevelDetectMode.PEAK.value
            assert result.m_get_count(ImportAction.REJECTED) == 0
        except Exception:
            raise
        finally:
            pass

    def test_bad_types_are_rejected_per_field(self) -> None:
        """Verify bad container or primitive field types reject locally while valid fields apply."""
        try:
            result = self.__m_merge(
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
                    SettingsJsonKeys.GRAPH: {
                        SettingsJsonKeys.EDGES: ImportLoaderConstants.NOT_A_LIST
                    },
                    SettingsJsonKeys.LAYOUT: {
                        SettingsJsonKeys.NODE_POSITIONS: [
                            NodeIdNormalizer.s_ToDomNodeId(NodeIds.GATE)
                        ]
                    },
                }
            )
            document = result.m_get_document()
            assert document is not None
            assert document.m_get_nodes()[NodeIds.GATE].m_is_enabled() is True
            assert result.m_get_params(NodeIds.GATE)["thresh"] == GateConstants.DEFAULT_THRESH_DB
            assert result.m_get_params(NodeIds.GATE)["release"] == (
                ImportLoaderConstants.IN_DOMAIN_RELEASE_MS
            )
            assert result.m_get_count(ImportAction.REJECTED) == 6
            assert document.m_get_edges() == result.m_current.m_get_edges()
        except Exception:
            raise
        finally:
            pass

    def test_boolean_and_non_finite_numbers_are_refused(self) -> None:
        """Verify booleans and NaN/Inf numeric representations are rejected per field."""
        try:
            result = self.__m_merge(
                {
                    SettingsJsonKeys.NODES: {
                        NodeIds.GATE: {
                            SettingsJsonKeys.PARAMS: {
                                "thresh": True,
                                "hold": float("nan"),
                            }
                        }
                    }
                }
            )
            assert result.m_get_params(NodeIds.GATE)["thresh"] == GateConstants.DEFAULT_THRESH_DB
            assert result.m_get_paths(ImportAction.REJECTED) == [
                self.__m_gate_params_path("thresh"),
                self.__m_gate_params_path("hold"),
            ]
        except Exception:
            raise
        finally:
            pass

    def test_the_report_names_the_shape_of_a_value_in_words(self) -> None:
        """The from and to columns of the report show these words."""
        try:
            assert ReportValueFormatter.s_DescribeValue([1, 2]) == "a list of values"
            assert ReportValueFormatter.s_DescribeValue({"a": 1}) == "a group of settings"
            assert ReportValueFormatter.s_DescribeShape(True) == "on or off"
            assert ReportValueFormatter.s_DescribeShape(None) == "nothing"
        except Exception:
            raise
        finally:
            pass
