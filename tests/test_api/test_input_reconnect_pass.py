"""Unit tests for InputReconnectPass: mic loss detection and reopen by name (KD-017)."""

from pathlib import Path

from src.audio import AudioEngineStatus
from tests.support.mic_reconnect_rig import MicReconnectRig


class TestInputReconnectPass:
    """A dead mic stream becomes INPUT_LOST and is reopened on its new index when it returns."""

    @staticmethod
    def s_LoseMic(rig: MicReconnectRig) -> bool:
        """Start the engine, feed one block, then run passes until the stall is confirmed."""
        try:
            assert rig.m_engine.m_start().m_is_ok()
            assert rig.m_feed_block()
            assert rig.m_pass.m_run() == 0  # records the block count
            assert rig.m_pass.m_run() == 0  # first pass without a new block
            assert rig.m_pass.m_run() == 1  # second one: mic lost
            return True
        except Exception:
            raise
        finally:
            pass

    def test_healthy_mic_needs_no_attempt(self, tmp_path: Path) -> None:
        """While blocks keep arriving every pass returns 0 and nothing is rescanned."""
        rig = MicReconnectRig(tmp_path)
        try:
            assert rig.m_engine.m_start().m_is_ok()
            for _ in range(4):
                assert rig.m_feed_block()
                assert rig.m_pass.m_run() == 0
            assert rig.m_engine.m_get_status() == AudioEngineStatus.RUNNING
            assert rig.m_refresh_calls == 0
        except Exception:
            raise
        finally:
            rig.m_close()

    def test_stalled_mic_is_reported_lost(self, tmp_path: Path) -> None:
        """Two passes without a processed block stop the engine with status INPUT_LOST."""
        rig = MicReconnectRig(tmp_path)
        try:
            assert self.s_LoseMic(rig)
            assert rig.m_engine.m_get_status() == AudioEngineStatus.INPUT_LOST
            assert rig.m_pass.m_get_lost_device_name() == MicReconnectRig.MIC_NAME
        except Exception:
            raise
        finally:
            rig.m_close()

    def test_absent_mic_keeps_waiting(self, tmp_path: Path) -> None:
        """While the mic is unplugged each pass rescans, counts an attempt and stays INPUT_LOST."""
        rig = MicReconnectRig(tmp_path)
        try:
            assert self.s_LoseMic(rig)
            rig.m_unplug()
            assert rig.m_pass.m_run() == 1
            assert rig.m_pass.m_run() == 1
            assert rig.m_refresh_calls == 2
            assert rig.m_backend.m_refresh_calls == 2
            assert rig.m_engine.m_get_status() == AudioEngineStatus.INPUT_LOST
        except Exception:
            raise
        finally:
            rig.m_close()

    def test_replugged_mic_reopens_on_its_new_index(self, tmp_path: Path) -> None:
        """After a replug that moved the mic, the engine runs again on the new index."""
        rig = MicReconnectRig(tmp_path)
        try:
            assert self.s_LoseMic(rig)
            rig.m_unplug()
            assert rig.m_pass.m_run() == 1
            new_idx = rig.m_replug_shifted()
            assert rig.m_pass.m_run() == 1
            assert rig.m_engine.m_get_status() == AudioEngineStatus.RUNNING
            assert rig.m_engine.m_get_config().m_get_input_device_index() == new_idx
            assert rig.m_pass.m_get_lost_device_name() == ""
            assert rig.m_feed_block()
            assert rig.m_pass.m_run() == 0
        except Exception:
            raise
        finally:
            rig.m_close()

    def test_failed_reopen_stays_lost(self, tmp_path: Path) -> None:
        """A mic that is listed again but cannot be opened leaves the engine INPUT_LOST."""
        rig = MicReconnectRig(tmp_path)
        try:
            assert self.s_LoseMic(rig)
            rig.m_unplug()
            new_idx = rig.m_replug_shifted()
            rig.m_stack.m_factory.m_fail_device_indices.add(new_idx)
            assert rig.m_pass.m_run() == 1
            assert rig.m_engine.m_get_status() == AudioEngineStatus.INPUT_LOST
            rig.m_stack.m_factory.m_fail_device_indices.clear()
            assert rig.m_pass.m_run() == 1
            assert rig.m_engine.m_get_status() == AudioEngineStatus.RUNNING
        except Exception:
            raise
        finally:
            rig.m_close()

    def test_user_stop_or_shutdown_ends_the_wait(self, tmp_path: Path) -> None:
        """Stopping the engine clears INPUT_LOST; after shutdown a pass does nothing."""
        rig = MicReconnectRig(tmp_path)
        try:
            assert self.s_LoseMic(rig)
            assert rig.m_engine.m_stop().m_is_ok()
            assert rig.m_engine.m_get_status() == AudioEngineStatus.STOPPED
            assert rig.m_pass.m_run() == 0
            assert rig.m_refresh_calls == 0
            assert self.s_LoseMic(rig)
            rig.m_shut_down = True
            assert rig.m_pass.m_run() == 0
            assert rig.m_engine.m_get_status() == AudioEngineStatus.INPUT_LOST
        except Exception:
            raise
        finally:
            rig.m_close()
