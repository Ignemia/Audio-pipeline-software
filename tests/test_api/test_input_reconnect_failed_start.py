"""An engine that found no microphone at its start runs as soon as there is one."""

from pathlib import Path

import pytest

from src.audio import AudioEngineConfig, AudioEngineStatus
from src.config import SettingsDocumentEditor
from tests.support.mic_reconnect_rig import MicReconnectRig


class TestInputReconnectFailedStart:
    """The status ERROR after a failed start is not a stop by the user."""

    @staticmethod
    def c_StartWithoutMicrophone(rig: MicReconnectRig) -> list[dict[str, object]]:
        """Start with no device plugged in; return the devices that were taken away."""
        try:
            unplugged = rig.m_backend.m_devices
            rig.m_backend.m_devices = []
            assert rig.m_discovery.m_scan_devices().m_is_ok()
            rig.m_stack.m_factory.m_fail_device_indices = set(range(20))
            assert rig.m_engine.m_start().m_is_err()
            assert rig.m_engine.m_get_status() == AudioEngineStatus.ERROR
            return unplugged
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_PlugIn(rig: MicReconnectRig, devices: list[dict[str, object]]) -> bool:
        """Make the devices appear and let them open."""
        try:
            rig.m_backend.m_devices = devices
            rig.m_stack.m_factory.m_fail_device_indices = set()
            return True
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_RunningOn(rig: MicReconnectRig) -> str:
        """Return the name of the microphone that runs; empty when none does."""
        try:
            index = rig.m_engine.m_get_config().m_input_device_index
            if index is None or not rig.m_engine.m_is_running():
                return ""
            device = rig.m_discovery.m_find_device_by_index(index).m_get_data()
            return "" if device is None else device.m_name
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("is_saved", [True, False])
    def test_a_microphone_plugged_in_later_starts_the_audio(
        self, tmp_path: Path, is_saved: bool
    ) -> None:
        """The saved one is taken, or without one the default, as at the start of the app."""
        rig = MicReconnectRig(tmp_path)
        try:
            default = rig.m_discovery.m_get_default_input().m_get_data()
            assert default is not None
            others = [
                device.m_name
                for device in rig.m_discovery.m_get_input_devices()
                if device.m_name != default.m_name
            ]
            expected = others[0] if is_saved else default.m_name
            if is_saved:
                assert rig.m_store.m_update_document(
                    lambda document: SettingsDocumentEditor.s_ChangeGlobal(
                        document, {"input_device_name": expected}
                    )
                ).m_is_ok()
            devices = self.c_StartWithoutMicrophone(rig)
            assert rig.m_pass.m_run() == 1  # still none
            assert rig.m_engine.m_get_status() == AudioEngineStatus.ERROR

            self.c_PlugIn(rig, devices)
            assert rig.m_pass.m_run() == 1
            assert self.c_RunningOn(rig) == expected
            assert rig.m_feed_block()
            assert rig.m_pass.m_run() == 0
        except Exception:
            raise
        finally:
            rig.m_close()

    def test_a_microphone_that_does_not_open_is_tried_again(self, tmp_path: Path) -> None:
        """Another program holds it: the status stays ERROR, which the page shows as no sound."""
        rig = MicReconnectRig(tmp_path)
        try:
            rig.m_stack.m_factory.m_fail_device_indices = set(range(20))
            assert rig.m_engine.m_start().m_is_err()
            for _ in range(2):
                assert rig.m_pass.m_run() == 1
                assert rig.m_engine.m_get_status() == AudioEngineStatus.ERROR
            rig.m_stack.m_factory.m_fail_device_indices = set()
            assert rig.m_pass.m_run() == 1
            assert rig.m_engine.m_is_running()
        except Exception:
            raise
        finally:
            rig.m_close()

    def test_without_any_microphone_the_old_number_is_dropped(self, tmp_path: Path) -> None:
        """Monitor or Record before the next pass must not open what took the number since."""
        rig = MicReconnectRig(tmp_path)
        try:
            assert rig.m_engine.m_reconfigure(AudioEngineConfig(m_input_device_index=1)).m_is_ok()
            self.c_StartWithoutMicrophone(rig)
            assert rig.m_engine.m_get_config().m_input_device_index == 1

            assert rig.m_pass.m_run() == 1

            assert rig.m_engine.m_get_config().m_input_device_index is None
            assert rig.m_engine.m_get_status() == AudioEngineStatus.ERROR
        except Exception:
            raise
        finally:
            rig.m_close()

    def test_a_refresh_starts_the_audio(self, tmp_path: Path) -> None:
        """The user plugs the microphone in and presses the button of the page."""
        rig = MicReconnectRig(tmp_path)
        try:
            self.c_PlugIn(rig, self.c_StartWithoutMicrophone(rig))
            rescan = rig.m_discovery.m_restart_backend_and_scan
            assert rig.m_pass.m_run_refresh(rescan).m_is_ok()
            assert rig.m_engine.m_is_running()
        except Exception:
            raise
        finally:
            rig.m_close()

    def test_a_failed_start_while_the_microphone_is_lost_keeps_waiting_for_it(
        self, tmp_path: Path
    ) -> None:
        """Monitor or Record start the engine meanwhile; no other microphone may take over."""
        rig = MicReconnectRig(tmp_path)
        try:
            assert rig.m_engine.m_start().m_is_ok() and rig.m_feed_block()
            assert [rig.m_pass.m_run() for _ in range(3)] == [0, 0, 1]
            rig.m_unplug()
            rig.m_stack.m_factory.m_fail_device_indices = set(range(20))
            assert rig.m_pass.m_run() == 1
            assert rig.m_engine.m_start().m_is_err()
            rig.m_stack.m_factory.m_fail_device_indices = set()
            assert rig.m_pass.m_run() == 1
            assert not rig.m_engine.m_is_running()

            index = rig.m_replug_shifted()
            assert rig.m_pass.m_run() == 1
            assert self.c_RunningOn(rig) == MicReconnectRig.MIC_NAME
            assert rig.m_engine.m_get_config().m_input_device_index == index
        except Exception:
            raise
        finally:
            rig.m_close()

    def test_a_stop_ends_the_wait_and_a_new_choice_does_not(self, tmp_path: Path) -> None:
        """After a stop the audio stays off, also when a microphone appears."""
        rig = MicReconnectRig(tmp_path)
        try:
            self.c_PlugIn(rig, self.c_StartWithoutMicrophone(rig))
            assert rig.m_engine.m_reconfigure(AudioEngineConfig(m_input_device_index=1)).m_is_ok()
            assert rig.m_engine.m_is_start_owed()
            assert rig.m_engine.m_stop().m_is_ok()
            assert rig.m_pass.m_run() == 0
            assert rig.m_engine.m_get_status() == AudioEngineStatus.STOPPED
            assert rig.m_refresh_calls == 0
        except Exception:
            raise
        finally:
            rig.m_close()
