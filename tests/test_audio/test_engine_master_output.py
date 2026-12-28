"""Engine feeds the master sink every block and the monitor per target, during Rec A/B (D6)."""

from pathlib import Path

import numpy as np

from src.audio import MonitorOutputTarget, RecordingManifestKeys
from src.dsp_graph import AuditionSelection
from tests.support.master_output_engine_stack import MasterOutputEngineStack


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
