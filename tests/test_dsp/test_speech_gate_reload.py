"""A downloaded model is picked up by rebuilding the detector runner, without a restart."""

import pytest

from src.dsp_nodes.speech_gate import SpeechGateNode, VadExecutionMode
from src.dsp_nodes.speech_gate.vad_runner_factory import VadRunnerFactory
from tests.support.scripted_vad_runner import ScriptedVadRunner
from tests.support.speech_gate_harness import SpeechGateHarness as H
from tests.support.speech_gate_test_constants import SpeechGateTestConstants as K


class TestSpeechGateReload:
    """m_reload_vad_model rebuilds unpinned runners and leaves injected (pinned) runners alone."""

    def test_unpinned_node_installs_the_rebuilt_runner(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """After the model appears the factory result replaces the heuristic fallback."""
        try:
            node = SpeechGateNode(
                sample_rate=K.RATE, execution_mode=VadExecutionMode.SYNCHRONOUS
            )
            built: list[ScriptedVadRunner] = []

            def fake_factory(_backend: object, _path: object) -> ScriptedVadRunner:
                """Pretend the model file now exists."""
                runner = ScriptedVadRunner(H.s_Flat(10, 0.9))
                built.append(runner)
                return runner

            monkeypatch.setattr(
                VadRunnerFactory, "s_CreateWithFallback", staticmethod(fake_factory)
            )
            assert node.m_reload_vad_model() is True
            assert len(built) == 1
        except Exception:
            raise
        finally:
            pass

    def test_pinned_runner_is_never_replaced(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Tests and offline tools inject a runner; reloading must keep it."""
        try:
            node = H.s_Make(ScriptedVadRunner(H.s_Flat(10, 0.9)))
            calls: list[int] = []
            monkeypatch.setattr(
                VadRunnerFactory,
                "s_CreateWithFallback",
                staticmethod(lambda *_a: calls.append(1)),
            )
            assert node.m_reload_vad_model() is False
            assert calls == []
        except Exception:
            raise
        finally:
            pass
