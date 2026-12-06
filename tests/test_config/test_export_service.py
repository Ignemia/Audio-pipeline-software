"""Unit tests for the audio-only settings export document (Task 21-001A.1)."""

import json
import re
from datetime import datetime, timezone

from src.api.routes import ApiRouteConstants, HttpStatusMapper
from src.config.export_service import (
    SettingsExportConstants,
    SettingsExportSections,
    SettingsExportService,
)
from src.config.schema import (
    SettingsJsonKeys,
    SettingsSchemaConstants,
    UserSettingsDocument,
)
from src.config.state_store import PipelineStateStoreService
from src.config.storage import InMemorySettingsRepository
from src.dsp_core import StatusCode


class ExportProbeConstants:
    """Fixed clock and expected literals for filename assertions."""

    FIXED_INSTANT: datetime = datetime(2026, 12, 4, 9, 12, 44, tzinfo=timezone.utc)
    EXPECTED_FILENAME: str = "resonantaudio-settings-v4-20261204.json"
    FILENAME_PATTERN: str = r"^resonantaudio-settings-v4-\d{8}\.json$"
    MISSING_PATH_STATUS: int = 404


class TestSettingsExportService:
    """Export projects the audio setup only, stamps it, and never writes or mutates."""

    def setup_method(self) -> None:
        self.service = SettingsExportService()
        self.store = PipelineStateStoreService(repository=InMemorySettingsRepository())
        assert self.store.initialize().m_is_ok()

    def _document(self) -> UserSettingsDocument:
        return self.store.get_document_snapshot()

    def test_export_document_is_a_stamped_object_root(self) -> None:
        result = self.service.build_export_document(self._document())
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
        assert document[SettingsExportConstants.SECTIONS] == SettingsExportSections.get_names(
            SettingsExportConstants.ALL_SECTIONS
        )

    def test_export_is_audio_only(self) -> None:
        document = self.service.build_export_document(self._document()).m_get_data()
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

    def test_sections_match_the_emitted_payload(self) -> None:
        nodes_only = self.service.build_export_document(
            self._document(),
            frozenset({SettingsExportSections.NODES}),
        )
        assert nodes_only.m_is_ok()
        payload = nodes_only.m_get_data()
        assert payload is not None
        assert list(payload.keys()).count(SettingsJsonKeys.NODES) == 1
        assert SettingsJsonKeys.GLOBAL not in payload
        assert payload[SettingsExportConstants.SECTIONS] == [SettingsExportSections.NODES.value]

    def test_empty_section_selection_is_invalid(self) -> None:
        result = self.service.build_export_document(self._document(), frozenset())
        assert result.m_is_err()
        assert result.m_get_code() == StatusCode.INVALID_PARAMETER
        assert result.m_get_message() == SettingsExportConstants.MSG_EMPTY_SECTION

    def test_unrecognised_section_selector_is_reported_not_fatal(self) -> None:
        resolved, unknown = SettingsExportSections.resolve(["nodes", "bogus"])
        assert unknown == ["bogus"]
        assert resolved == frozenset({SettingsExportSections.NODES})
        resolved_all, unknown_all = SettingsExportSections.resolve(None)
        assert resolved_all == SettingsExportConstants.ALL_SECTIONS
        assert unknown_all == []

    def test_exported_nodes_match_the_document_models(self) -> None:
        document = self._document()
        payload = self.service.build_export_document(document).m_get_data()
        assert payload is not None
        exported_nodes = payload[SettingsJsonKeys.NODES]
        assert isinstance(exported_nodes, dict)
        for node_id, model in document.get_nodes().items():
            assert exported_nodes[node_id] == model.to_dict()

    def test_exported_positions_match_the_document_coordinates(self) -> None:
        document = self._document()
        payload = self.service.build_export_document(document).m_get_data()
        assert payload is not None
        layout = payload[SettingsJsonKeys.LAYOUT]
        assert isinstance(layout, dict)
        positions = layout[SettingsJsonKeys.NODE_POSITIONS]
        assert positions == {
            key: model.to_dict() for key, model in document.get_node_positions().items()
        }

    def test_filename_and_content_disposition_follow_the_templates(self) -> None:
        filename = self.service.build_filename(ExportProbeConstants.FIXED_INSTANT)
        assert filename == ExportProbeConstants.EXPECTED_FILENAME
        assert re.match(ExportProbeConstants.FILENAME_PATTERN, filename)
        header = self.service.build_content_disposition(ExportProbeConstants.FIXED_INSTANT)
        assert header == SettingsExportConstants.CONTENT_DISPOSITION_TEMPLATE.format(
            filename=filename
        )
        assert filename in header
        assert header.startswith(SettingsExportConstants.CONTENT_DISPOSITION_TEMPLATE.split("{")[0])

    def test_filename_suffix_is_bounded_and_slugified(self) -> None:
        filename = self.service.build_filename(ExportProbeConstants.FIXED_INSTANT, " live/setup! ")
        assert filename.startswith(ExportProbeConstants.EXPECTED_FILENAME.removesuffix(".json"))
        assert len(filename) <= len(ExportProbeConstants.EXPECTED_FILENAME) + (
            SettingsExportConstants.MAX_FILENAME_SUFFIX_CHARS + 1
        )
        assert "../" not in filename

    def test_export_never_dirty_or_flush_the_store(self) -> None:
        before = self.store.get_sync_status()
        assert self.service.build_export_document(self._document()).m_is_ok()
        assert self.service.build_export_document(self._document()).m_is_ok()
        after = self.store.get_sync_status()
        assert after.get_revision() == before.get_revision()
        assert after.get_save_count() == before.get_save_count()
        assert after.is_dirty() == before.is_dirty()

    def test_export_message_never_maps_to_http_404(self) -> None:
        result = self.service.build_export_document(self._document())
        assert HttpStatusMapper.map_status(result) != ExportProbeConstants.MISSING_PATH_STATUS
        for message in (
            result.m_get_message(),
            SettingsExportConstants.MSG_MISSING_SECTION,
            SettingsExportConstants.MSG_EMPTY_SECTION,
            SettingsExportConstants.MSG_UNKNOWN_SECTION,
        ):
            assert ApiRouteConstants.NOT_FOUND_TOKEN not in message.lower()
