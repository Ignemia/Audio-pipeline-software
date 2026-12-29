"""Settings files that still hold a removed setting load as before."""

import json
from pathlib import Path

import pytest

from src.config import (
    DefaultSettingsFactory,
    ImportAction,
    LocalJsonSettingsRepository,
    PipelineStateStoreService,
    SettingsSchemaConstants,
)
from src.dsp_cli import NodeSettingsLoader
from src.dsp_core import NodeIds
from src.dsp_nodes.io_common import IoNodeParamKeys
from src.dsp_nodes.speech_gate import SpeechGateNode, SpeechGateParamKeys
from tests.support.loader_probe import LoaderProbe

# "Singing opens gate", and the path of the detector model (2026-12-29).
REMOVED = {"singingOpensGate": True, "modelPath": "C:/models/other_vad.onnx"}


class TestRemovedParameter:
    """The settings file at the start, an offline run, and an exported file that is imported."""

    @staticmethod
    def c_Document(node_id: str) -> dict[str, object]:
        """Return a small document of this version that holds the removed settings."""
        try:
            params = {**REMOVED, "hangoverMs": 420.0}
            version = SettingsSchemaConstants.CURRENT_SCHEMA_VERSION
            return {"schema_version": version, "nodes": {node_id: {"params": params}}}
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("node_id", [NodeIds.SPEECH_GATE, "node-speech-gate"])
    def test_a_saved_file_loads_without_it(self, tmp_path: Path, node_id: str) -> None:
        """The keys are gone before the node could refuse them; the other values stay."""
        try:
            repo = LocalJsonSettingsRepository(config_dir=tmp_path)
            text = json.dumps(self.c_Document(node_id))
            repo.m_get_settings_path().write_text(text, encoding="utf-8")
            store = PipelineStateStoreService(repository=repo)
            assert store.m_initialize().m_is_ok()
            saved = store.m_get_document_snapshot().m_get_nodes()[NodeIds.SPEECH_GATE]
            params = saved.m_get_params()
            assert not set(REMOVED) & set(params) and params["hangoverMs"] == 420.0
            node = SpeechGateNode()
            applied = node.m_apply_saved_batch(params, enabled=True, mode=saved.m_get_mode())
            assert applied.m_is_ok(), applied.m_get_message()
        except Exception:
            raise
        finally:
            pass

    def test_the_command_line_takes_an_old_file_too(self, tmp_path: Path) -> None:
        """A settings file of the app is also what an offline run of the node reads."""
        try:
            path = tmp_path / "settings.json"
            path.write_text(json.dumps(self.c_Document(NodeIds.SPEECH_GATE)), encoding="utf-8")
            settings = NodeSettingsLoader.s_Load(path, NodeIds.SPEECH_GATE).m_get_data()
            assert settings is not None and settings.m_params == {"hangoverMs": 420.0}
            assert NodeSettingsLoader.s_ValidateKeys(settings, SpeechGateParamKeys).m_is_ok()
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("node_id", [NodeIds.SPEECH_GATE, "node-speech-gate"])
    def test_an_import_leaves_it_out_and_rejects_nothing(self, node_id: str) -> None:
        """The report calls it skipped; the other values are taken over."""
        try:
            document = DefaultSettingsFactory.s_CreateDefaultDocument()
            probe = LoaderProbe(document, self.c_Document(node_id))
            params = probe.m_get_params(NodeIds.SPEECH_GATE)
            assert not set(REMOVED) & set(params) and params["hangoverMs"] == 420.0
            assert probe.m_get_count(ImportAction.REJECTED) == 0
            skipped = probe.m_get_paths(ImportAction.SKIPPED)
            assert all(any(path.endswith(key) for path in skipped) for key in REMOVED)
        except Exception:
            raise
        finally:
            pass

    def test_the_old_device_name_of_the_output_is_left_out(self, tmp_path: Path) -> None:
        """It can hold a person's name, so it must not stay where an export would show it."""
        try:
            version = SettingsSchemaConstants.CURRENT_SCHEMA_VERSION
            params = {"dest": "Ann's cable", "gain": 2.5, "outputCap": -3.0}
            document = {"schema_version": version, "nodes": {NodeIds.OUTPUT: {"params": params}}}
            kept = {"gain": 2.5, "outputCap": -3.0}
            repo = LocalJsonSettingsRepository(config_dir=tmp_path)
            path = repo.m_get_settings_path()
            path.write_text(json.dumps(document), encoding="utf-8")
            store = PipelineStateStoreService(repository=repo)
            outcome = store.m_initialize().m_get_data()
            assert outcome is not None and not outcome.m_get_warnings()
            saved = store.m_get_document_snapshot().m_get_nodes()[NodeIds.OUTPUT].m_get_params()
            probe = LoaderProbe(DefaultSettingsFactory.s_CreateDefaultDocument(), document)
            for taken in (saved, probe.m_get_params(NodeIds.OUTPUT)):
                assert "dest" not in taken and {key: taken[key] for key in kept} == kept
            assert probe.m_get_count(ImportAction.REJECTED) == 0
            settings = NodeSettingsLoader.s_Load(path, NodeIds.OUTPUT).m_get_data()
            assert settings is not None and settings.m_params == kept
            assert NodeSettingsLoader.s_ValidateKeys(settings, IoNodeParamKeys).m_is_ok()
        except Exception:
            raise
        finally:
            pass
