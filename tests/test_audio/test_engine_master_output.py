"""Engine feeds the master sink every block and the monitor per target, during Rec A/B (D6)."""

from pathlib import Path

import numpy as np
import pytest

from src.audio import MonitorOutputTarget, RecordingManifestKeys
from src.dsp_graph import AuditionSelection
from tests.support.dummy_gain_node import DummyGainNode
from tests.support.master_output_engine_stack import MasterOutputEngineStack

SOLO_SETTLE_BLOCKS = 64  # the switch to the soloed filter and the output queue are done


class TestEngineMasterOutput:
    """T-ENG-01/02, T-HOS-06: master, monitor, browser and recorder run together."""

    def test_hardware_monitor_and_master_during_recording(self, tmp_path: Path) -> None:
        """Monitor target hardware: both sinks play while recording; the browser gets nothing."""
        try:
            stack = MasterOutputEngineStack(tmp_path, MonitorOutputTarget.HARDWARE_DEVICE)
            try:
                assert stack.m_recorder.m_start_recording(AuditionSelection()).m_is_ok()
                assert stack.m_feed(16, 0.25)
                master = stack.m_drain(monitor=False)
                monitor = stack.m_drain(monitor=True)
                np.testing.assert_allclose(master[64:, 0], 0.25, atol=2e-3)
                np.testing.assert_allclose(monitor[64:, 1], 0.25, atol=2e-3)
                assert not stack.m_browser.m_drop_stale_and_check_chunk(256)
                manifest = stack.m_recorder.m_stop_recording().m_get_data()
                assert manifest is not None
                assert manifest.m_to_dict()[RecordingManifestKeys.FRAME_COUNT] == 16 * 128
            finally:
                stack.m_close()
        except Exception:
            raise
        finally:
            pass

    def test_browser_monitor_keeps_playing_while_recording(self, tmp_path: Path) -> None:
        """Monitor target browser: browser ring and master sink fed during recording (D6)."""
        try:
            stack = MasterOutputEngineStack(tmp_path, MonitorOutputTarget.BROWSER_PAGE)
            try:
                assert stack.m_recorder.m_start_recording(AuditionSelection()).m_is_ok()
                assert stack.m_feed(16, 0.5)
                assert stack.m_browser.m_drop_stale_and_check_chunk(256)
                np.testing.assert_allclose(stack.m_drain(monitor=False)[64:, 0], 0.5, atol=2e-3)
                assert not stack.m_drain(monitor=True).any()
            finally:
                stack.m_close()
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("target", list(MonitorOutputTarget))
    def test_solo_is_heard_by_the_user_only(
        self, tmp_path: Path, target: MonitorOutputTarget
    ) -> None:
        """TESTS-AUDIO-02: the call gets the whole chain; the user hears the soloed filter."""
        try:
            voice, first_gain, second_gain = 0.8, 0.5, 0.25
            stack = MasterOutputEngineStack(
                tmp_path,
                target,
                (DummyGainNode("first", "First", first_gain),
                 DummyGainNode("second", "Second", second_gain)),
            )
            try:
                solo = AuditionSelection.s_FromNodeIds(["first"])
                assert stack.m_pipeline.m_set_audition_selection(solo).m_is_ok()
                master = heard = np.empty(0)
                for _ in range(SOLO_SETTLE_BLOCKS):
                    assert stack.m_feed(1, voice)
                    master = stack.m_drain(monitor=False)
                    heard = stack.m_drain(monitor=True)
                if target == MonitorOutputTarget.BROWSER_PAGE:
                    assert not heard.any()  # the headphones are silent: the page plays it
                    stack.m_browser.m_flush_ring()
                    assert stack.m_feed(2, voice)
                    assert stack.m_browser.m_drop_stale_and_check_chunk(256)
                    heard = np.frombuffer(stack.m_browser.m_read_pcm_chunk(256), dtype="<f4")
                np.testing.assert_allclose(master, voice * first_gain * second_gain, atol=1e-4)
                np.testing.assert_allclose(heard, voice * first_gain, atol=1e-4)
            finally:
                stack.m_close()
        except Exception:
            raise
        finally:
            pass
