"""Settings that name the removed ResonantVAD detector load as Silero, and the user is told."""

import json
from pathlib import Path

import pytest

from src.config import (
    DefaultSettingsFactory,
    LocalJsonSettingsRepository,
    PipelineStateStoreService,
    SettingsSchemaConstants,
)
from src.dsp_core import NodeIds
from tests.support.loader_probe import LoaderProbe

NOTICE = SettingsSchemaConstants.MSG_DETECTOR_REMOVED
CURRENT = SettingsSchemaConstants.CURRENT_SCHEMA_VERSION


class TestRemovedDetector:
    """The settings file at the start, and an exported file that is imported."""

    @staticmethod
    def c_Document(node_id: str = NodeIds.SPEECH_GATE) -> dict[str, object]:
        """Return a small document of this version that names the removed detector."""
        try:
            params = {
                "backend": "Resonant_CNN",
                "modelPath": "C:/models/resonant_vad_cnn.onnx",
                "hangoverMs": 420.0,
            }
            return {"schema_version": CURRENT, "nodes": {node_id: {"params": params}}}
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("node_id", [NodeIds.SPEECH_GATE, "node-speech-gate"])
    def test_a_saved_file_loads_as_silero_and_says_so_once(
        self, tmp_path: Path, node_id: str
    ) -> None:
        """The other values stay, the old file is kept, and the next start is silent."""
        try:
            repo = LocalJsonSettingsRepository(config_dir=tmp_path)
            old = json.dumps(self.c_Document(node_id))
            repo.m_get_settings_path().write_text(old, encoding="utf-8")
            store = PipelineStateStoreService(repository=repo)
            assert store.m_initialize().m_is_ok()
            params = store.m_get_document_snapshot().m_get_nodes()[NodeIds.SPEECH_GATE]
            assert params.m_get_params()["backend"] == "silero_onnx"
            assert params.m_get_params()["modelPath"] == ""
            assert params.m_get_params()["hangoverMs"] == 420.0
            assert NOTICE in str(store.m_get_sync_status().m_to_dict()["notice"])
            copies = [path.read_text(encoding="utf-8") for path in tmp_path.glob("settings.v*")]
            assert old in copies
            assert "resonant" not in repo.m_get_settings_path().read_text(encoding="utf-8").lower()
            again = PipelineStateStoreService(repository=repo)
            assert again.m_initialize().m_is_ok()
            assert again.m_get_sync_status().m_to_dict()["notice"] == ""
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("has_version", [True, False])
    def test_an_imported_file_chooses_silero_with_a_note(self, has_version: bool) -> None:
        """Also over another detector, and for a file without a version; the file stays as it is."""
        try:
            document = DefaultSettingsFactory.s_CreateDefaultDocument()
            nodes = document.m_get_nodes()
            nodes[NodeIds.SPEECH_GATE] = nodes[NodeIds.SPEECH_GATE].m_with_updates(
                params={"backend": "heuristic"}
            )
            payload = self.c_Document()
            if not has_version:
                del payload["schema_version"]
            before = json.dumps(payload)
            probe = LoaderProbe(document.m_with_updates(nodes=nodes), payload)
            params = probe.m_get_params(NodeIds.SPEECH_GATE)
            assert (params["backend"], params["hangoverMs"]) == ("silero_onnx", 420.0)
            assert NOTICE in probe.m_report.m_get_notes()
            assert json.dumps(payload) == before
        except Exception:
            raise
        finally:
            pass

    def test_other_detectors_give_no_note(self) -> None:
        """A file with the heuristic detector is taken over as it is."""
        try:
            payload = {"nodes": {NodeIds.SPEECH_GATE: {"params": {"backend": "heuristic"}}}}
            probe = LoaderProbe(DefaultSettingsFactory.s_CreateDefaultDocument(), payload)
            assert probe.m_get_params(NodeIds.SPEECH_GATE)["backend"] == "heuristic"
            assert NOTICE not in probe.m_report.m_get_notes()
        except Exception:
            raise
        finally:
            pass
