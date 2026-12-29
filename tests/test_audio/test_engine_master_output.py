"""Engine feeds the master sink every block and the monitor per target, during Rec A/B (D6)."""

from pathlib import Path

import numpy as np
import pytest

from src.audio import MonitorOutputTarget, RecordingManifestKeys
from src.dsp_core import NodeIds
from src.dsp_graph import AuditionSelection
from tests.support.audition_switcher import AuditionSwitcher
from tests.support.browser_pcm_reader import BrowserPcmReader
from tests.support.bypass_probe import BypassProbe
from tests.support.dummy_gain_node import DummyGainNode
from tests.support.master_output_engine_stack import MasterOutputEngineStack

LOUD_BLOCKS = 40
SILENT_BLOCKS = 8
FADE_IN_BLOCKS = 2  # the output starts with a short fade (MasterOutputConstants.CUT_FADE_MS)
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
                for _ in range(FADE_IN_BLOCKS):
                    stack.m_drain(monitor=False)
                    stack.m_drain(monitor=True)
                master = stack.m_drain(monitor=False)
                monitor = stack.m_drain(monitor=True)
                np.testing.assert_allclose(master[:, 0], 0.25, atol=2e-3)
                np.testing.assert_allclose(monitor[:, 1], 0.25, atol=2e-3)
                assert not stack.m_browser.m_drop_stale_and_check_chunk()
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
                assert stack.m_browser.m_drop_stale_and_check_chunk()
                for _ in range(FADE_IN_BLOCKS):
                    stack.m_drain(monitor=False)
                np.testing.assert_allclose(stack.m_drain(monitor=False)[:, 0], 0.5, atol=2e-3)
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
                assert AuditionSwitcher.s_Switch(stack.m_pipeline, solo).m_is_ok()
                master = heard = np.empty(0)
                for _ in range(SOLO_SETTLE_BLOCKS):
                    assert stack.m_feed(1, voice)
                    master = stack.m_drain(monitor=False)
                    heard = stack.m_drain(monitor=True)
                if target == MonitorOutputTarget.BROWSER_PAGE:
                    assert not heard.any()  # the headphones are silent: the page plays it
                    stack.m_browser.m_flush_ring()
                    assert stack.m_feed(2, voice)
                    assert stack.m_browser.m_drop_stale_and_check_chunk()
                    heard = np.frombuffer(stack.m_browser.m_read_pcm_chunk(), dtype="<f4")
                np.testing.assert_allclose(master, voice * first_gain * second_gain, atol=1e-4)
                np.testing.assert_allclose(heard, voice * first_gain, atol=1e-4)
            finally:
                stack.m_close()
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_PageLevel(stack: MasterOutputEngineStack, sound: np.ndarray) -> float:
        """Play the sound and return the level of its last 6 blocks as the page gets them."""
        try:
            stack.m_browser.m_flush_ring()  # only what is played from now on
            for block in sound.reshape(-1, stack.BLOCK):
                assert stack.m_feed_block(block)
            heard = BrowserPcmReader.s_ReadQueued(stack.m_browser)
            assert heard.size == sound.size
            return float(np.sqrt(np.mean(heard[-6 * stack.BLOCK :] ** 2)))
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("node_id", [NodeIds.HPF, NodeIds.LIMITER, NodeIds.AEC])
    def test_a_soloed_filter_starts_clean_after_a_restart(
        self, tmp_path: Path, node_id: str
    ) -> None:
        """TESTS-AUDIO-07: Solo, stop, start: silence stays silent, no old voice comes back."""
        try:
            stack = MasterOutputEngineStack(
                tmp_path, MonitorOutputTarget.BROWSER_PAGE, (BypassProbe.s_Node(node_id, {}),)
            )
            try:
                solo = AuditionSelection.s_FromNodeIds([node_id])
                assert AuditionSwitcher.s_Switch(stack.m_pipeline, solo).m_is_ok()
                time_s = np.arange(LOUD_BLOCKS * stack.BLOCK) / stack.RATE
                loud = (0.7 * np.sin(2.0 * np.pi * 150.0 * time_s)).astype(np.float32)
                before = self.c_PageLevel(stack, loud)
                assert before > 0.1

                assert stack.m_engine.m_stop().m_is_ok()
                assert stack.m_engine.m_start().m_is_ok()
                stack.m_browser.m_flush_ring()  # what was played before the stop is not asked
                assert stack.m_feed(SILENT_BLOCKS, 0.0)
                count = SILENT_BLOCKS * stack.BLOCK
                heard = BrowserPcmReader.s_ReadQueued(stack.m_browser)
                assert heard.size == count
                assert float(np.max(np.abs(heard))) < 1e-3
                # silent, but not dead; the echo canceller without a speaker passes the voice
                assert self.c_PageLevel(stack, loud) == pytest.approx(before, rel=0.05)
            finally:
                stack.m_close()
        except Exception:
            raise
        finally:
            pass
