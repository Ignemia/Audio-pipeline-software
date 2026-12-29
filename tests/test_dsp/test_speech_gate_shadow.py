"""Audition shadow clones: they start no worker, no broadcast, warm-up, sync (decision D10)."""

import time

import pytest

from src.dsp_nodes.speech_gate.vad_runner_factory import VadRunnerFactory
from tests.support.scripted_vad_runner import ScriptedVadRunner
from tests.support.speech_gate_harness import SpeechGateHarness as H
from tests.support.speech_gate_test_constants import SpeechGateTestConstants as K


class TestSpeechGateShadow:
    """Clone isolation from external PTT hooks and thread hygiene."""

    def test_clone_is_independent_and_never_broadcasts(self) -> None:
        """The clone has the same class/params, is not broadcast-enabled, primary is."""
        try:
            node = H.s_Make(ScriptedVadRunner(H.s_Flat(400, 0.95), K.HOP_20MS))
            assert node.m_set_parameter(K.KEY_LOOKAHEAD, 100).m_is_ok()
            clone = node.m_create_audition_clone()
            assert clone.m_parameters[K.KEY_LOOKAHEAD] == 100
            assert type(clone) is type(node) and clone is not node
            assert node.m_is_vad_broadcast_enabled() is True
            assert clone.m_is_vad_broadcast_enabled() is False
            assert clone.m_get_all_parameters() == node.m_get_all_parameters()
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_SpeechRunner(*_request: object) -> ScriptedVadRunner:
        """A detector that hears speech all the time."""
        try:
            return ScriptedVadRunner(H.s_Flat(400, 0.95), K.HOP_20MS)
        except Exception:
            raise
        finally:
            pass

    def test_clone_edges_are_not_published_and_no_thread_starts(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A clone that hears speech queues no PTT event; without a primary thread, no thread."""
        try:
            monkeypatch.setattr(VadRunnerFactory, "m_create_with_fallback", self.c_SpeechRunner)
            node = H.s_Make(self.c_SpeechRunner())
            clone = node.m_create_audition_clone()
            assert clone.m_is_async_worker_running() is False
            H.s_Run(clone, H.s_Tone(1.0))
            assert clone.m_get_vad_snapshot().m_active is True
            sink: list = []
            assert clone.m_consume_vad_events(sink, 64) == 0 and sink == []
            assert clone.m_is_async_worker_running() is False
        except Exception:
            raise
        finally:
            pass

    def test_clone_of_a_running_node_waits_for_the_control_thread(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The copy decides inline and starts no thread; with a worker it uses that."""
        node = H.s_Make(self.c_SpeechRunner())
        clone = None
        try:
            monkeypatch.setattr(VadRunnerFactory, "m_create_with_fallback", self.c_SpeechRunner)
            assert node.m_start_async_worker().m_is_ok()
            clone = node.m_create_audition_clone()
            assert clone.m_is_async_worker_running() is False
            H.s_Run(clone, H.s_Tone(1.0))
            assert clone.m_is_async_worker_running() is False
            assert clone.m_get_vad_snapshot().m_active is True
            assert clone.m_start_async_worker().m_is_ok()
            assert clone.m_reset()
            tone = H.s_Tone(0.02)
            deadline = time.monotonic() + 10.0
            while not clone.m_get_vad_snapshot().m_active and time.monotonic() < deadline:
                H.s_Run(clone, tone)
                time.sleep(0.005)
            assert clone.m_get_vad_snapshot().m_active is True
            assert clone.m_is_async_worker_running() is True
            sink: list = []
            assert clone.m_consume_vad_events(sink, 64) == 0 and sink == []
        except Exception:
            raise
        finally:
            node.m_stop_async_worker()
            if clone is not None:
                clone.m_stop_async_worker()

    def test_slider_step_while_soloed_keeps_the_detector_warm(self) -> None:
        """A threshold or time copied to the clone starts no new warm-up; its decision stays."""
        try:
            node = H.s_Make(ScriptedVadRunner(H.s_Flat(400, 0.95), K.HOP_20MS))
            clone = H.s_Make(ScriptedVadRunner(H.s_Flat(400, 0.95), K.HOP_20MS))
            H.s_Run(clone, H.s_Tone(1.0))
            assert H.s_Metric(clone, "speech_active") is True
            assert node.m_set_parameter(K.KEY_HANGOVER, 400.0).m_is_ok()
            assert clone.m_sync_from(node)
            assert clone.m_parameters[K.KEY_HANGOVER] == 400.0
            clone.m_process(H.s_Tone(0.0027))
            assert H.s_Metric(clone, K.TEL_WARMUP) == 0
            assert H.s_Metric(clone, "speech_active") is True
        except Exception:
            raise
        finally:
            pass

    def test_sync_from_copies_params_but_restarts_warmup(self) -> None:
        """A new lookahead is copied, the detector state is not: warm-up restarts at 10."""
        try:
            node = H.s_Make(ScriptedVadRunner(H.s_Flat(400, 0.95), K.HOP_20MS))
            clone = node.m_create_audition_clone()
            node.m_set_parameter(K.KEY_LOOKAHEAD, 100)
            H.s_Run(node, H.s_Tone(1.0))
            assert clone.m_sync_from(node)
            assert clone.m_parameters[K.KEY_LOOKAHEAD] == 100
            clone.m_process(H.s_Tone(0.0027))
            assert H.s_Metric(clone, K.TEL_WARMUP) == K.WARMUP_HOPS
        except Exception:
            raise
        finally:
            pass
