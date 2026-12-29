"""The detector's model path: only the app's own model folder, and never in a shared file."""

from pathlib import Path

import pytest

from src.common import RepositoryRoot
from src.config import (
    DefaultSettingsFactory,
    ImportAction,
    ImportReportJsonKeys,
    SettingsExportService,
    SettingsImportConstants,
    SettingsJsonKeys,
    UserSettingsDocument,
)
from src.dsp_core import NodeIds
from src.dsp_inference import ModelAssetLocator
from src.dsp_nodes.speech_gate import SileroVadRunner, SpeechGateNode, SpeechGateParamKeys
from tests.support.loader_probe import LoaderProbe

GATE = NodeIds.SPEECH_GATE
KEY = SpeechGateParamKeys.MODEL_PATH
OWN_FILE = "silero_vad.onnx"


class TestModelPathStaysLocal:
    """A settings file can come from anybody, so it must not name files to open."""

    @staticmethod
    def c_WithOwnPath() -> UserSettingsDocument:
        """The settings of a new user who chose a model file by name."""
        try:
            document = DefaultSettingsFactory.s_CreateDefaultDocument()
            nodes = document.m_get_nodes()
            nodes[GATE] = nodes[GATE].m_with_updates(params={KEY: OWN_FILE})
            return document.m_with_updates(nodes=nodes)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        "path",
        [
            "//server/share/x.onnx",
            str(Path(__file__).resolve()),
            "../../main.py",
            f"{ModelAssetLocator.s_ModelDir()}/../x.onnx",
            f"{ModelAssetLocator.s_ModelDir()}_other/x.onnx",
            ".",
        ],
    )
    def test_a_path_outside_the_model_folder_is_refused_unopened(
        self, monkeypatch: pytest.MonkeyPatch, path: str
    ) -> None:
        """Edit, saved value and detector: nobody looks whether the file is there."""
        opened: list[str] = []
        real_look = Path.is_file

        def look(asked: Path) -> bool:
            """Note which file is looked at; the project file is the way to the model folder."""
            if asked.name != RepositoryRoot.MARKER_FILE:
                opened.append(str(asked))
            return real_look(asked)

        try:
            node = SpeechGateNode()
            monkeypatch.setattr(Path, "is_file", look)
            assert node.m_apply_parameter_batch({KEY: path}).m_is_err()
            assert node.m_restore_parameter(KEY, path).m_is_err()
            assert node.m_get_parameter(KEY).m_get_data() == ""
            assert SileroVadRunner().m_load(path).m_is_err()
            assert opened == []
        except Exception:
            raise
        finally:
            pass

    def test_a_file_in_the_model_folder_is_found_by_name_and_by_path(self) -> None:
        """Setups that name the shipped model go on working."""
        try:
            full = Path(ModelAssetLocator.s_ModelDir()) / OWN_FILE
            for path in (OWN_FILE, str(full), full.as_posix(), f" ./{OWN_FILE} "):
                assert Path(ModelAssetLocator.s_InModelDir(path)) == full
                assert SpeechGateNode().m_validate_parameter(KEY, path).m_is_ok()
        except Exception:
            raise
        finally:
            pass

    def test_the_path_is_not_exported(self) -> None:
        """The other parameters of the speech gate still are."""
        try:
            exported = SettingsExportService().m_build_export_document(self.c_WithOwnPath())
            document = exported.m_get_data()
            assert document is not None
            nodes = document[SettingsJsonKeys.NODES]
            assert isinstance(nodes, dict)
            params = nodes[GATE][SettingsJsonKeys.PARAMS]
            assert KEY not in params and SpeechGateParamKeys.BACKEND in params
        except Exception:
            raise
        finally:
            pass

    def test_an_import_skips_the_path_and_says_so(self) -> None:
        """This computer keeps its own; the rest of the node is taken over."""
        try:
            params = {KEY: "//server/share/x.onnx", SpeechGateParamKeys.HANGOVER_MS: 400.0}
            payload = {SettingsJsonKeys.NODES: {GATE: {SettingsJsonKeys.PARAMS: params}}}
            probe = LoaderProbe(self.c_WithOwnPath(), payload)
            merged = probe.m_get_params(GATE)
            assert merged[KEY] == OWN_FILE and merged[SpeechGateParamKeys.HANGOVER_MS] == 400.0
            skipped = probe.m_get_actions(ImportAction.SKIPPED)
            assert [entry[ImportReportJsonKeys.REASON] for entry in skipped] == [
                SettingsImportConstants.MSG_SKIPPED_LOCAL_PARAM
            ]
        except Exception:
            raise
        finally:
            pass
