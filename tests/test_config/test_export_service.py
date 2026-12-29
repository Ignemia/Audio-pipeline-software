"""Unit tests for the audio-only settings export document (Task 21-001A.1)."""

import copy
import json
import re
from typing import Any

from src.config import (
    ImportAction,
    InMemorySettingsRepository,
    PipelineStateStoreService,
    SettingsExportConstants,
    SettingsExportService,
    SettingsJsonKeys,
    SettingsSchemaConstants,
    UserSettingsDocument,
)
from src.dsp_core import StatusCode
from tests.support.export_probe_constants import ExportProbeConstants
from tests.support.loader_probe import LoaderProbe


class TestSettingsExportService:
    """Export projects the audio setup only, stamps it, and never writes or mutates."""

    def setup_method(self) -> bool:
        """Create export service and initialized in-memory state store."""
        try:
            self.m_service: SettingsExportService = SettingsExportService()
            self.m_store: PipelineStateStoreService = PipelineStateStoreService(
                repository=InMemorySettingsRepository()
            )
            assert self.m_store.m_initialize().m_is_ok()
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_document(self) -> UserSettingsDocument:
        """Return current user settings snapshot from store."""
        try:
            return self.m_store.m_get_document_snapshot()
        except Exception:
            raise
        finally:
            pass

    def test_export_document_is_a_stamped_object_root(self) -> None:
        """Verify exported document is JSON-serializable with version, kind, and timestamp."""
        try:
            result = self.m_service.m_build_export_document(self.__m_document())
            assert result.m_is_ok()
            assert result.m_get_code() == StatusCode.OK
            document = result.m_get_data()
            assert isinstance(document, dict)
            assert json.loads(json.dumps(document)) == document
            assert document[SettingsJsonKeys.SCHEMA_VERSION] == (
                SettingsSchemaConstants.CURRENT_SCHEMA_VERSION
            )
            assert document[SettingsExportConstants.DOCUMENT_KIND] == (
                SettingsExportConstants.DOCUMENT_KIND_VALUE
            )
            assert SettingsExportConstants.EXPORTED_AT_ISO in document
            assert document[SettingsExportConstants.SECTIONS] == (
                list(ExportProbeConstants.EXPECTED_SECTIONS)
            )
        except Exception:
            raise
        finally:
            pass

    def test_export_is_audio_only(self) -> None:
        """Verify ephemeral UI layout/session keys are stripped from audio export."""
        try:
            document = self.m_service.m_build_export_document(self.__m_document()).m_get_data()
            assert document is not None
            assert SettingsJsonKeys.UI not in document
            assert SettingsJsonKeys.SAVED_AT_ISO not in document
            graph = document[SettingsJsonKeys.GRAPH]
            assert isinstance(graph, dict)
            assert SettingsJsonKeys.AUDITION not in graph
            assert SettingsJsonKeys.ACTIVE_NODES in graph
            assert SettingsJsonKeys.EDGES in graph
            layout = document[SettingsJsonKeys.LAYOUT]
            assert isinstance(layout, dict)
            assert SettingsJsonKeys.NODE_POSITIONS in layout
        except Exception:
            raise
        finally:
            pass

    def test_exported_nodes_match_the_document_models(self) -> None:
        """Every node as it is stored, but for the parameters that stay on this computer."""
        try:
            document = self.__m_document()
            payload = self.m_service.m_build_export_document(document).m_get_data()
            assert payload is not None
            exported_nodes = payload[SettingsJsonKeys.NODES]
            assert isinstance(exported_nodes, dict)
            for node_id, model in document.m_get_nodes().items():
                stored = model.m_to_dict()
                local_keys = SettingsExportConstants.LOCAL_PARAMS.get(node_id, frozenset())
                params = model.m_get_params()
                stored[SettingsJsonKeys.PARAMS] = {
                    key: value for key, value in params.items() if key not in local_keys
                }
                assert exported_nodes[node_id] == stored
        except Exception:
            raise
        finally:
            pass

    def test_no_sound_device_is_named_in_an_export_or_taken_from_a_file(self) -> None:
        """Device names can hold a person's name; an older file must not move my devices."""
        try:
            mine = self.__m_document()
            theirs = {
                "input_device_name": "Ann's microphone",
                "input_device_host_api": "Windows WASAPI",
                "input_device_index": 7,
                "monitor_device_name": "Ann's headphones",
                "master_output_device": "Ann's cable",
                "user_virtual_outputs": ["Ann's mixer"],
            }
            payload = {
                "global": theirs,
                "nodes": {
                    "input": {"params": {"dev": "Ann's microphone"}},
                    "output": {"params": {"dest": "Ann's cable"}},
                    "aec": {"params": {"refDevice": "Ann's speakers"}},
                },
            }
            probe = LoaderProbe(mine, payload)
            merged = probe.m_get_document()
            assert merged is not None
            assert merged.m_to_dict() == mine.m_to_dict()
            assert len(probe.m_get_actions(ImportAction.SKIPPED)) == len(theirs) + 3

            exported = self.m_service.m_build_export_document(mine).m_get_data()
            assert exported is not None
            shared: Any = exported
            assert not set(theirs) & set(shared["global"])
            for node_id, key in (("input", "dev"), ("output", "dest"), ("aec", "refDevice")):
                assert key not in shared["nodes"][node_id]["params"]
        except Exception:
            raise
        finally:
            pass

    def test_exported_positions_match_the_document_coordinates(self) -> None:
        """Verify exported layout coordinates match NodePosition2D dictionaries."""
        try:
            document = self.__m_document()
            payload = self.m_service.m_build_export_document(document).m_get_data()
            assert payload is not None
            layout = payload[SettingsJsonKeys.LAYOUT]
            assert isinstance(layout, dict)
            positions = layout[SettingsJsonKeys.NODE_POSITIONS]
            assert positions == {
                key: model.m_to_dict() for key, model in document.m_get_node_positions().items()
            }
        except Exception:
            raise
        finally:
            pass

    def test_filename_follows_the_template(self) -> None:
        """Verify the deterministic export filename."""
        try:
            filename = self.m_service.m_build_filename(ExportProbeConstants.FIXED_INSTANT)
            assert filename == ExportProbeConstants.EXPECTED_FILENAME
            assert re.match(ExportProbeConstants.FILENAME_PATTERN, filename)
        except Exception:
            raise
        finally:
            pass

    def __m_empty(self, value: object) -> int:
        """Clear every dict and list inside value, innermost first; return the count cleared."""
        try:
            if not isinstance(value, (dict, list)):
                return 0
            children = value.values() if isinstance(value, dict) else value
            cleared = sum(self.__m_empty(child) for child in children)
            value.clear()
            return cleared + 1
        except Exception:
            raise
        finally:
            pass

    def test_changing_the_payload_leaves_the_document_unchanged(self) -> None:
        """Verify the export payload shares no container with the settings document."""
        try:
            document = self.__m_document()
            before = copy.deepcopy(document.m_to_dict())
            payload = self.m_service.m_build_export_document(document).m_get_data()
            assert payload is not None
            assert self.__m_empty(payload) > 1
            assert document.m_to_dict() == before
        except Exception:
            raise
        finally:
            pass
