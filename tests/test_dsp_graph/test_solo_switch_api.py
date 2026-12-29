"""Solo and monitor switches: the clones are ready before the audio thread needs them."""

from collections.abc import Iterator

import pytest

from src.dsp_core import NodeIds
from src.dsp_graph import AuditionMode, AuditionSelection
from src.dsp_nodes.speech_gate import SpeechGateNode
from tests.support.solo_switch_rig import SoloSwitchRig
from tests.support.speech_gate_test_constants import SpeechGateTestConstants as K

GATE = NodeIds.SPEECH_GATE
SOLO_GATE = (NodeIds.INPUT, NodeIds.SPEECH_GATE)


@pytest.fixture(name="rig")
def Open_Rig(monkeypatch: pytest.MonkeyPatch) -> Iterator[SoloSwitchRig]:
    """A graph that plays; closed again after the test."""
    playing = SoloSwitchRig(monkeypatch)
    try:
        yield playing
    except Exception:
        raise
    finally:
        assert playing.m_close()


class TestSoloSwitchApi:
    """Building a clone can load a model, which takes longer than an audio block lasts."""

    def test_audio_thread_builds_loads_and_starts_nothing(self, rig: SoloSwitchRig) -> None:
        """Solo on, changed, off and on again: both sides of every fade are ready."""
        try:
            clicks: tuple[tuple[str, ...], ...] = (
                (GATE,), (NodeIds.INPUT, GATE), (NodeIds.INPUT,), (GATE,), (NodeIds.OUTPUT,)
            )
            for ids in clicks:
                assert rig.m_click(*ids)
                assert len(rig.m_hear(5)) == 5
            assert rig.m_audio_thread_worked() == []
            assert len(rig.m_builds.m_thread_names) == 4  # input and gate, for each side
        except Exception:
            raise
        finally:
            pass

    def test_monitor_and_output_play_on_while_the_detector_loads(self, rig: SoloSwitchRig) -> None:
        """The switch happens when the clone is ready; no block waits for it."""
        try:
            rig.m_may_load.clear()
            rig.m_loading.clear()
            click = rig.m_click_later(GATE)
            assert rig.m_loading.wait(rig.WAIT_S)
            assert rig.m_hear(20) == [()] * 20
            assert click.is_alive()
            rig.m_may_load.set()
            click.join(rig.WAIT_S)
            assert rig.m_hear(3)[-1] == SOLO_GATE
        except Exception:
            raise
        finally:
            pass

    def test_second_click_while_the_first_one_loads(self, rig: SoloSwitchRig) -> None:
        """Each request fades away from what the one before it selected, so they take turns."""
        try:
            rig.m_may_load.clear()
            rig.m_loading.clear()
            clicks = [rig.m_click_later(GATE)]
            assert rig.m_loading.wait(rig.WAIT_S)
            clicks.append(rig.m_click_later(NodeIds.INPUT))
            assert rig.m_hear(20) == [()] * 20
            rig.m_may_load.set()
            for click in clicks:
                click.join(rig.WAIT_S)
            assert rig.m_hear(3)[-1] == (NodeIds.INPUT,)
            assert rig.m_audio_thread_worked() == []
        except Exception:
            raise
        finally:
            pass

    def test_solo_again_after_the_detector_was_changed(self, rig: SoloSwitchRig) -> None:
        """The gate and a clone from before get theirs on the request's thread."""
        try:
            assert rig.m_click(GATE) and rig.m_click(NodeIds.OUTPUT)
            assert len(rig.m_hear(5)) == 5
            rig.m_loads.clear()
            wanted: dict[str, object] = {K.KEY_BACKEND: K.BACKEND_HEURISTIC}
            assert rig.m_gate.m_prepare_vad_change(wanted)
            loaded = len(rig.m_loads)
            changed = rig.m_executor.m_execute(lambda: rig.m_gate.m_apply_parameter_batch(wanted))
            assert changed.m_is_ok()
            assert rig.m_click(GATE)
            assert rig.m_hear(3)[-1] == SOLO_GATE
            assert len(rig.m_loads) == loaded
            assert rig.m_audio_thread_worked() == []
        except Exception:
            raise
        finally:
            pass

    def test_a_soloed_gate_follows_the_change_while_it_plays(self, rig: SoloSwitchRig) -> None:
        """The audio thread syncs the clone it plays, with the detector loaded for it."""
        try:
            assert rig.m_click(GATE)
            assert rig.m_hear(3)[-1] == SOLO_GATE
            rig.m_loads.clear()
            wanted: dict[str, object] = {K.KEY_BACKEND: K.BACKEND_HEURISTIC}
            assert rig.m_gate.m_prepare_vad_change(wanted)
            changed = rig.m_executor.m_execute(lambda: rig.m_gate.m_apply_parameter_batch(wanted))
            assert changed.m_is_ok()
            assert rig.m_hear(3)[-1] == SOLO_GATE
            clone = rig.m_pipe.m_get_shadow_pool().m_get_current().m_get_nodes()[-1]
            assert clone.m_get_parameter(K.KEY_BACKEND).m_get_data() == K.BACKEND_HEURISTIC
            assert rig.m_audio_thread_worked() == []
        except Exception:
            raise
        finally:
            pass

    def test_clone_that_cannot_be_built_leaves_the_monitor_alone(
        self, rig: SoloSwitchRig, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The request fails and the selection stays, instead of a solo that plays the output."""
        try:
            monkeypatch.setattr(SpeechGateNode, "m_create_audition_clone", None)
            assert not rig.m_click(GATE)
            assert rig.m_hear(3) == [()] * 3
            selection: AuditionSelection = rig.m_pipe.m_get_audition_selection()
            assert selection.m_mode == AuditionMode.MASTER_OUTPUT
        except Exception:
            raise
        finally:
            pass
