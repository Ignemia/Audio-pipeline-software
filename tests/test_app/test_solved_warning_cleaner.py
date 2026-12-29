"""A start warning about the microphone is taken back once it is no longer true."""

from pathlib import Path

import pytest

from src.app.device_routing_parts import DeviceRoutingParts
from src.app.launcher_constants import LauncherConstants
from src.config import SettingsDocumentEditor, SettingsJsonKeys, StateStoreConstants
from tests.support.mic_reconnect_rig import MicReconnectRig


class TestSolvedWarningCleaner:
    """The pass of the reconnect thread, run by hand on mock devices."""

    NO_SOUND: str = f"{LauncherConstants.MSG_ENGINE_START_ERR}: no microphone"
    NO_MIC: str = f"{StateStoreConstants.MSG_SAVED_MIC_MISSING_PREFIX} 'x'; default"
    BAD_GRAPH: str = f"{StateStoreConstants.MSG_SAVED_GRAPH_REJECTED_PREFIX}: a circle"

    @pytest.mark.parametrize(
        ("saved_name", "is_started", "left"),
        [
            (MicReconnectRig.MIC_NAME, False, [NO_SOUND, NO_MIC, BAD_GRAPH]),
            ("Unplugged", True, [NO_MIC, BAD_GRAPH]),
            (MicReconnectRig.MIC_NAME, True, [BAD_GRAPH]),
        ],
    )
    def test_only_what_is_solved_goes(
        self, tmp_path: Path, saved_name: str, is_started: bool, left: list[str]
    ) -> None:
        """No sound, sound from another microphone, and sound from the saved one."""
        rig = MicReconnectRig(tmp_path)
        try:
            chosen = rig.m_store.m_update_document(
                lambda document: SettingsDocumentEditor.s_ChangeGlobal(
                    document, {SettingsJsonKeys.INPUT_DEVICE_NAME: saved_name}
                )
            )
            assert chosen.m_is_ok()
            for warning in (self.NO_SOUND, self.NO_MIC, self.BAD_GRAPH):
                rig.m_store.m_add_warning(warning)
            routing = DeviceRoutingParts(rig.m_engine, rig.m_discovery, rig.m_store)
            if is_started:
                assert rig.m_engine.m_start().m_is_ok()
            routing.m_input_reconnect.m_tick()
            status = rig.m_store.m_get_sync_status().m_to_dict()
            assert status["warnings"] == left
        except Exception:
            raise
        finally:
            rig.m_engine.m_stop()
