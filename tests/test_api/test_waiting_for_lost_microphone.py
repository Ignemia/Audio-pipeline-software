"""While the microphone is lost nothing but the reconnect pass opens one (XTHREAD-01)."""

from collections.abc import Iterator
from pathlib import Path

import pytest

from src.api import ApiResponseKeys, ApiRouteConstants
from src.audio import (
    AudioEngineConfig,
    AudioEngineConstants,
    AudioEngineStatus,
    BufferSizePreset,
    ReconfigureOutcome,
)
from src.config import SettingsDocumentEditor, SettingsJsonKeys, StateStoreConstants
from tests.support.api_harness import ApiHarness
from tests.support.mic_reconnect_rig import MicReconnectRig


@pytest.fixture(name="rig")
def Lose_Microphone(tmp_path: Path) -> Iterator[MicReconnectRig]:
    """A started engine whose microphone was lost and is unplugged; its number is taken."""
    made = MicReconnectRig(tmp_path)
    try:
        assert made.m_engine.m_start().m_is_ok()
        assert made.m_feed_block() and made.m_pass.m_run() == 0
        assert made.m_pass.m_run() == 0 and made.m_pass.m_run() == 1
        made.m_unplug()
        assert made.m_pass.m_run() == 1
        yield made
    except Exception:
        raise
    finally:
        made.m_close()


class TestWaitingForLostMicrophone:
    """The number of a lost microphone can belong to another one after each reconnect pass."""

    def test_a_start_does_not_open_the_old_number(self, rig: MicReconnectRig) -> None:
        """The other microphone at that number stays closed, and the wait goes on."""
        try:
            opened = rig.m_stack.m_factory.m_open_count
            started = rig.m_engine.m_start()
            assert started.m_get_message() == AudioEngineConstants.MSG_WAITING_FOR_INPUT
            assert rig.m_engine.m_get_status() == AudioEngineStatus.INPUT_LOST
            assert rig.m_stack.m_factory.m_open_count == opened
            new_index = rig.m_replug_shifted()
            assert rig.m_pass.m_run() == 1 and rig.m_engine.m_is_running()
            assert rig.m_engine.m_get_config().m_input_device_index == new_index
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("is_saved", [False, True])
    def test_a_change_waits_for_the_microphone(self, rig: MicReconnectRig, is_saved: bool) -> None:
        """A new buffer size is kept and used once the microphone is found again."""
        try:
            engine = rig.m_engine
            opened = rig.m_stack.m_factory.m_open_count
            index = engine.m_get_config().m_input_device_index
            wanted = AudioEngineConfig(index, m_buffer_size=BufferSizePreset.STABLE)
            change = engine.m_reconfigure_saved if is_saved else engine.m_reconfigure
            assert change(wanted).m_get_data() == ReconfigureOutcome.WAITING
            assert engine.m_get_status() == AudioEngineStatus.INPUT_LOST
            assert rig.m_stack.m_factory.m_open_count == opened
            rig.m_replug_shifted()
            assert rig.m_pass.m_run() == 1 and engine.m_is_running()
            assert engine.m_get_config().m_buffer_size == BufferSizePreset.STABLE
        except Exception:
            raise
        finally:
            pass

    def test_a_found_microphone_that_does_not_open_leaves_the_old_number_alone(
        self, rig: MicReconnectRig
    ) -> None:
        """There is no way back to the config of before: its number is out of date."""
        try:
            new_index = rig.m_replug_shifted()
            factory = rig.m_stack.m_factory
            factory.m_fail_device_indices.add(new_index)
            opened = factory.m_open_count
            assert rig.m_pass.m_run() == 1
            assert factory.m_open_count == opened + 1
            assert rig.m_engine.m_get_status() == AudioEngineStatus.INPUT_LOST
        except Exception:
            raise
        finally:
            pass

    def test_the_default_microphone_is_reopened_without_a_name(self, tmp_path: Path) -> None:
        """No microphone was ever chosen, so there is no name: the system's default one counts."""
        rig = MicReconnectRig(tmp_path)
        try:
            assert rig.m_engine.m_reconfigure(AudioEngineConfig()).m_is_ok()
            assert rig.m_engine.m_start().m_is_ok()
            assert rig.m_pass.m_run() == 0 and rig.m_pass.m_run() == 0
            assert rig.m_pass.m_run() == 1
            assert rig.m_engine.m_get_status() == AudioEngineStatus.INPUT_LOST
            assert rig.m_pass.m_run() == 1 and rig.m_engine.m_is_running()
        except Exception:
            raise
        finally:
            rig.m_close()

    def test_a_profile_does_not_take_another_microphone(self, tmp_path: Path) -> None:
        """The saved microphone is unplugged: the default one stays closed, the wait goes on."""
        harness = ApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            stored = harness.m_state_store.m_update_document(
                lambda document: SettingsDocumentEditor.s_ChangeGlobal(
                    document, {SettingsJsonKeys.INPUT_DEVICE_NAME: "Unplugged mic"}
                )
            )
            assert stored.m_is_ok(), stored.m_get_message()
            not_default = harness.m_backend.m_default_indices[0] + 3
            assert harness.m_engine.m_reconfigure(AudioEngineConfig(not_default)).m_is_ok()
            assert harness.m_engine.m_start().m_is_ok()
            harness.m_engine.m_stop(AudioEngineStatus.INPUT_LOST)
            opened = harness.m_stream_factory.m_open_count

            status, answer = harness.m_request_json(
                "POST", "/api/profiles/apply", {"profile": "light_gaming", "earbuds": False}
            )

            assert status == ApiRouteConstants.HTTP_OK, answer
            assert harness.m_engine.m_get_status() == AudioEngineStatus.INPUT_LOST
            assert harness.m_stream_factory.m_open_count == opened
            assert StateStoreConstants.MSG_SAVED_MIC_AWAITED_SUFFIX in str(answer)
        except Exception:
            raise
        finally:
            harness.m_shutdown()

    def test_the_page_is_told_to_wait(self, tmp_path: Path) -> None:
        """The monitor and the buffer size are kept; a recording without sound is refused."""
        harness = ApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            assert harness.m_engine.m_start().m_is_ok()
            harness.m_engine.m_stop(AudioEngineStatus.INPUT_LOST)
            opened = harness.m_stream_factory.m_open_count
            waiting = AudioEngineConstants.MSG_WAITING_FOR_INPUT

            status, answer = harness.m_request_json(
                "POST", ApiRouteConstants.ROUTE_MONITOR, {SettingsJsonKeys.ENABLED: True}
            )
            assert status == ApiRouteConstants.HTTP_OK and answer["message"] == waiting
            assert answer["data"][ApiResponseKeys.MONITOR_ENABLED] is True
            status, answer = harness.m_request_json(
                "PUT", ApiRouteConstants.ROUTE_GLOBAL, {SettingsJsonKeys.BUFFER_SIZE: 512}
            )
            assert status == ApiRouteConstants.HTTP_OK and answer["message"].startswith(waiting)
            status, answer = harness.m_request_json(
                "POST", ApiRouteConstants.ROUTE_RECORDINGS_START, {}
            )
            assert status == ApiRouteConstants.HTTP_CONFLICT and answer["message"] == waiting

            assert harness.m_engine.m_get_status() == AudioEngineStatus.INPUT_LOST
            assert harness.m_engine.m_get_config().m_monitor_enabled is True
            assert harness.m_engine.m_get_config().m_get_buffer_size_samples() == 512
            assert harness.m_stream_factory.m_open_count == opened
        except Exception:
            raise
        finally:
            harness.m_shutdown()
