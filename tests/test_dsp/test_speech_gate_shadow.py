"""Audition shadow clones: lazy worker, no broadcast, warm-up, sync (decision D10)."""

from tests.support.scripted_vad_runner import ScriptedVadRunner
from tests.support.speech_gate_harness import SpeechGateHarness as H
from tests.support.speech_gate_test_constants import SpeechGateTestConstants as K


class TestSpeechGateShadow:
    """Clone isolation from external PTT hooks and thread hygiene."""

    def test_clone_is_independent_and_never_broadcasts(self) -> None:
        """The clone has the same class/params, is not broadcast-enabled, primary is."""
        try:
            node = H.s_Make(ScriptedVadRunner(H.s_Flat(400, 0.95), K.HOP_20MS))
            clone = node.m_create_audition_clone()
            assert type(clone) is type(node) and clone is not node
            assert node.m_is_vad_broadcast_enabled() is True
            assert clone.m_is_vad_broadcast_enabled() is False
            assert clone.m_get_all_parameters() == node.m_get_all_parameters()
        except Exception:
            raise
        finally:
            pass

    def test_clone_edges_are_not_published_and_worker_is_lazy(self) -> None:
        """Processing audio on a clone produces no consumable VAD events and starts no thread."""
        try:
            node = H.s_Make(ScriptedVadRunner(H.s_Flat(400, 0.95), K.HOP_20MS))
            clone = node.m_create_audition_clone()
            assert clone.m_is_async_worker_running() is False
            H.s_Run(clone, H.s_Tone(1.0))
            sink: list = []
            assert clone.m_consume_vad_events(sink, 64) == 0 and sink == []
            assert clone.m_is_async_worker_running() is False
        except Exception:
            raise
        finally:
            pass

    def test_sync_from_copies_params_but_restarts_warmup(self) -> None:
        """m_sync_from copies parameters; detector state is NOT copied: warm-up restarts at 10."""
        try:
            node = H.s_Make(ScriptedVadRunner(H.s_Flat(400, 0.95), K.HOP_20MS))
            clone = node.m_create_audition_clone()
            node.m_set_parameter(K.KEY_LOOKAHEAD, 100)
            H.s_Run(node, H.s_Tone(1.0))
            assert clone.m_sync_from(node)
            assert clone.m_get_parameter(K.KEY_LOOKAHEAD).m_get_data() == 100
            clone.m_process(H.s_Tone(0.0027))
            assert H.s_Metric(clone, K.TEL_WARMUP) == K.WARMUP_HOPS
        except Exception:
            raise
        finally:
            pass
