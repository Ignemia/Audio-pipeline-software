"""A preview or a detector that cannot be prepared says why, and is not taken for "none"."""

from unittest.mock import Mock

import pytest

from src.dsp_core import DspLog
from src.dsp_graph import AudioGraphService, AudioPipelineService, GraphConstants
from src.dsp_graph.audition_shadow_pool import AuditionShadowPool
from src.dsp_graph.voice_model_reloader import VoiceModelReloader
from src.dsp_nodes.speech_gate import (
    HeuristicVadRunner,
    SileroVadRunner,
    SpeechGateNode,
    SpeechGateParamKeys,
    VadRunnerFactory,
)


class TestPreparationFailuresLogged:
    """Failures of the control thread's preparations reach the log."""

    def test_a_copy_that_cannot_be_built_is_logged(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """The log names the node and keeps the reason."""
        try:
            logged = Mock(return_value=True)
            monkeypatch.setattr(DspLog, "s_Error", logged)
            node = Mock()
            node.m_get_node_id.return_value = "eq"
            node.m_create_audition_clone.side_effect = OSError("no model file")
            table = AuditionShadowPool().m_get_outgoing()
            assert table.m_prepare_clones((node,), playing=()) is False
            assert logged.call_args.args == (GraphConstants.MSG_PREVIEW_NOT_PREPARED, "eq")
            assert "no model file" in str(logged.call_args.kwargs["exc"].__cause__.__cause__)
        except Exception:
            raise
        finally:
            pass

    def test_a_failing_speech_gate_keeps_the_others_and_is_reported(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The reload answers with the node's error, not with "no speech gate uses it"."""
        try:
            logged = Mock(return_value=True)
            monkeypatch.setattr(DspLog, "s_Error", logged)
            broken, working = Mock(spec=SpeechGateNode), Mock(spec=SpeechGateNode)
            broken.m_get_node_id.return_value = "speech_gate"
            broken.m_prepare_vad_model.side_effect = OSError("locked")
            graph = Mock()
            graph.m_get_all_nodes.return_value = [broken, working]
            pool = Mock()
            pool.m_get_nodes.return_value = []
            prepared = VoiceModelReloader(graph, pool).m_prepare("silero_onnx")
            assert [item.m_host for item in prepared] == [broken, working]
            assert prepared[0].m_detector is None
            assert logged.call_args.args[1] == "speech_gate"
        except Exception:
            raise
        finally:
            pass

    def test_a_detector_that_cannot_be_built_is_reported(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The speech gate passes the failure on; the log keeps the reason."""
        try:
            logged = Mock(return_value=True)
            monkeypatch.setattr(DspLog, "s_Error", logged)
            node = SpeechGateNode()
            broken = Mock(side_effect=OSError("model file locked"))
            monkeypatch.setattr(HeuristicVadRunner, "m_is_ready", lambda _runner: False)
            monkeypatch.setattr(SileroVadRunner, "m_is_ready", lambda _runner: False)
            monkeypatch.setattr(VadRunnerFactory, "m_create_with_fallback", broken)
            graph, pool = Mock(), Mock()
            graph.m_get_all_nodes.return_value = [node]
            pool.m_get_nodes.return_value = []
            backend = str(node.m_get_all_parameters()[SpeechGateParamKeys.BACKEND])
            prepared = VoiceModelReloader(graph, pool).m_prepare(backend)
            assert [(item.m_host, item.m_detector) for item in prepared] == [(node, None)]
            assert "model file locked" in str(logged.call_args.kwargs["exc"])
        except Exception:
            raise
        finally:
            pass

    def test_a_preparation_that_breaks_is_an_error(self) -> None:
        """An empty list would read as "no speech gate uses the model", also one level up."""
        try:
            graph = Mock()
            graph.m_get_all_nodes.return_value = []
            pool = Mock()
            pool.m_get_nodes.side_effect = OSError("gone")
            with pytest.raises(RuntimeError):
                VoiceModelReloader(graph, pool).m_prepare("silero_onnx")
            pipeline = AudioPipelineService(graph_service=AudioGraphService())
            with pytest.MonkeyPatch.context() as patch:
                patch.setattr(VoiceModelReloader, "m_prepare", Mock(side_effect=OSError("gone")))
                with pytest.raises(RuntimeError):
                    pipeline.m_prepare_voice_models("silero_onnx")
        except Exception:
            raise
        finally:
            pass
