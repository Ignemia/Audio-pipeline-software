"""Unit tests for InputReconnectPass: mic loss detection and reopen by name (KD-017)."""

import threading
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock

import pytest

from src.audio import (
    AudioDeviceInfo,
    AudioEngineConfig,
    AudioEngineConstants,
    AudioEngineStatus,
    ReconfigureOutcome,
)
from src.config import SettingsDocumentEditor
from src.diagnostics import RuntimeLog
from src.dsp_core import ServiceResult
from src.dsp_graph import AudioPipelineService
from tests.support.engine_command_test_constants import EngineCommandTestConstants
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

    def test_a_fault_in_every_block_is_not_a_lost_mic(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The mic delivers and the processing fails: the engine goes on and shows the fault."""
        rig = MicReconnectRig(tmp_path)
        try:
            broken = MagicMock(side_effect=ValueError("broken block"))
            monkeypatch.setattr(AudioPipelineService, "m_process_block", broken)
            assert rig.m_engine.m_start().m_is_ok()
            for failed in range(5):
                rig.m_stack.m_stream().m_inject_samples(rig.m_stack.m_block(failed))
                assert rig.m_stack.m_wait_until(
                    lambda before=failed: rig.m_engine.m_get_dsp_error_count() > before
                )
                assert rig.m_pass.m_run() == 0
            assert rig.m_engine.m_get_blocks_processed() == 0
            assert rig.m_engine.m_get_status() == AudioEngineStatus.RUNNING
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
            assert rig.m_pass.m_run() == 1  # reopens the microphone it remembered
            index = rig.m_engine.m_get_config().m_input_device_index
            assert index is not None
            device = rig.m_discovery.m_find_device_by_index(index).m_get_data()
            assert device is not None and device.m_name == MicReconnectRig.MIC_NAME
        except Exception:
            raise
        finally:
            rig.m_close()

    def test_the_mic_comes_back_through_its_own_sound_system(self, tmp_path: Path) -> None:
        """Without WASAPI a mic is listed once per system; the first one is not always its own."""
        rig = MicReconnectRig(tmp_path)
        try:
            rig.m_backend.m_host_apis = [{"name": "MME"}, {"name": "Windows DirectSound"}]
            rig.m_backend.m_devices = [
                {"name": MicReconnectRig.MIC_NAME, "hostapi": system, "max_input_channels": 1}
                for system in (0, 1)
            ]
            assert rig.m_discovery.m_scan_devices().m_is_ok()
            assert self.s_LoseMic(rig)  # the one with index 1
            assert rig.m_pass.m_run() == 1
            assert rig.m_engine.m_get_status() == AudioEngineStatus.RUNNING
            assert rig.m_engine.m_get_config().m_input_device_index == 1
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
            assert rig.m_engine.m_get_config().m_input_device_index == new_idx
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

    def test_new_mic_chosen_by_the_user_replaces_the_lost_one(self, tmp_path: Path) -> None:
        """KD-031: after running on another mic, a later loss waits for that mic, not the first."""
        rig = MicReconnectRig(tmp_path)
        try:
            assert self.s_LoseMic(rig)
            other = next(
                d
                for d in rig.m_discovery.m_get_input_devices()
                if d.m_name != MicReconnectRig.MIC_NAME
            )
            cfg = AudioEngineConfig(m_input_device_index=other.m_index)
            assert rig.m_engine.m_reconfigure(cfg).m_is_ok()
            assert rig.m_feed_block()
            assert rig.m_pass.m_run() == 0
            rig.m_engine.m_stop(AudioEngineStatus.INPUT_LOST)
            assert rig.m_pass.m_run() == 1
            assert rig.m_engine.m_is_running()
            current = rig.m_engine.m_get_config().m_input_device_index
            assert current is not None
            found = rig.m_discovery.m_find_device_by_index(current).m_get_data()
            assert found is not None and found.m_name == other.m_name
        except Exception:
            raise
        finally:
            rig.m_close()

    @pytest.mark.parametrize("already_lost", [False, True])
    @pytest.mark.parametrize("is_saved", [False, True])
    def test_restart_after_a_stuck_worker_uses_the_saved_mic(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, is_saved: bool, already_lost: bool
    ) -> None:
        """KD-047: a saved mic replaces the old one; a refused change goes back to the old one."""
        monkeypatch.setattr(
            AudioEngineConstants, "STOP_JOIN_TIMEOUT_S", EngineCommandTestConstants.SHORT_JOIN_S
        )
        rig = MicReconnectRig(tmp_path)
        gate = threading.Event()
        try:
            rig.m_stack.m_probe.m_gate = gate
            assert rig.m_engine.m_start().m_is_ok()
            rig.m_stack.m_stream().m_inject_samples(rig.m_stack.m_block(0))
            assert rig.m_stack.m_probe.m_entered.wait(EngineCommandTestConstants.WAIT_S)
            worker = rig.m_engine.m_worker_thread
            assert worker is not None
            if already_lost:
                rig.m_engine.m_stop(AudioEngineStatus.INPUT_LOST)
                assert rig.m_pass.m_run() == 1
            other = next(
                d
                for d in rig.m_discovery.m_get_input_devices()
                if d.m_name != MicReconnectRig.MIC_NAME
            )
            cfg = AudioEngineConfig(m_input_device_index=other.m_index)
            engine = rig.m_engine
            change = engine.m_reconfigure_saved if is_saved else engine.m_reconfigure
            assert change(cfg).m_get_data() == ReconfigureOutcome.DEFERRED
            assert rig.m_engine.m_get_status() == AudioEngineStatus.INPUT_LOST
            gate.set()
            worker.join(timeout=EngineCommandTestConstants.WAIT_S)
            assert rig.m_pass.m_run() == 1
            assert rig.m_engine.m_is_running()
            index = rig.m_engine.m_get_config().m_input_device_index
            assert index is not None
            device = rig.m_discovery.m_find_device_by_index(index).m_get_data()
            assert device is not None
            expected = other.m_name if is_saved else MicReconnectRig.MIC_NAME
            assert device.m_name == expected
        except Exception:
            raise
        finally:
            gate.set()
            rig.m_close()

    @staticmethod
    def c_Scan(rig: MicReconnectRig, change: str) -> Any:
        """A forced device scan that first changes the world the way a refresh may find it."""
        try:

            def scan() -> ServiceResult[list[AudioDeviceInfo]]:
                """Unplug or shift the mic, then rescan like POST /api/devices/refresh does."""
                if change == "unplug":
                    rig.m_unplug()
                elif change == "shift":
                    rig.m_replug_shifted()
                elif change == "crash":
                    raise OSError("scan failed")
                return rig.m_discovery.m_restart_backend_and_scan()

            return scan
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("change", ["same", "shift"])
    def test_refresh_closes_the_mic_on_purpose_and_reopens_it_by_name(
        self, tmp_path: Path, change: str
    ) -> None:
        """KD-007/KD-011: a device refresh never leaves a dead stream; the mic comes back."""
        rig = MicReconnectRig(tmp_path)
        try:
            assert rig.m_engine.m_start().m_is_ok() and rig.m_feed_block()
            old_index = rig.m_engine.m_get_config().m_input_device_index
            rig.m_pass.m_run_refresh(self.c_Scan(rig, "shift" if change == "shift" else "same"))
            assert rig.m_engine.m_get_status() == AudioEngineStatus.RUNNING
            index = rig.m_engine.m_get_config().m_input_device_index
            assert index is not None and (index != old_index) is (change == "shift")
            found = rig.m_discovery.m_find_device_by_index(index).m_get_data()
            assert found is not None and found.m_name == MicReconnectRig.MIC_NAME
            assert rig.m_feed_block()
        except Exception:
            raise
        finally:
            rig.m_close()

    @pytest.mark.parametrize("was_lost", [False, True])
    def test_mic_chosen_during_the_scan_is_kept(self, tmp_path: Path, was_lost: bool) -> None:
        """A mic chosen during the scan wins over the old one.

        No request can do this: they all wait at the write gate (test_engine_write_gate_api).
        The case covers the pass's own guard, with a choice made on the scanning thread.
        """
        rig = MicReconnectRig(tmp_path)
        try:
            if was_lost:
                assert self.s_LoseMic(rig)
            else:
                assert rig.m_engine.m_start().m_is_ok() and rig.m_feed_block()
            other = next(
                d
                for d in rig.m_discovery.m_get_input_devices()
                if d.m_name != MicReconnectRig.MIC_NAME
            )

            def Choose_During_Scan() -> ServiceResult[list[AudioDeviceInfo]]:
                """Open and save the other microphone while the devices are scanned."""
                try:
                    found = rig.m_discovery.m_restart_backend_and_scan()
                    cfg = AudioEngineConfig(m_input_device_index=other.m_index)
                    assert rig.m_engine.m_reconfigure(cfg).m_is_ok()
                    patch: dict[str, object] = {"input_device_name": other.m_name}
                    assert rig.m_store.m_update_document(
                        lambda document: SettingsDocumentEditor.s_ChangeGlobal(document, patch)
                    ).m_is_ok()
                    return found
                except Exception:
                    raise
                finally:
                    pass

            rig.m_pass.m_run_refresh(Choose_During_Scan)
            assert rig.m_engine.m_is_running()
            index = rig.m_engine.m_get_config().m_input_device_index
            assert index is not None
            device = rig.m_discovery.m_find_device_by_index(index).m_get_data()
            assert device is not None and device.m_name == other.m_name
        except Exception:
            raise
        finally:
            rig.m_close()

    def test_refresh_with_the_mic_gone_waits_for_it(self, tmp_path: Path) -> None:
        """The mic vanished during the scan: INPUT_LOST, and the normal reconnect finds it later."""
        rig = MicReconnectRig(tmp_path)
        try:
            assert rig.m_engine.m_start().m_is_ok() and rig.m_feed_block()
            rig.m_pass.m_run_refresh(self.c_Scan(rig, "unplug"))
            assert rig.m_engine.m_get_status() == AudioEngineStatus.INPUT_LOST
            assert rig.m_pass.m_run() == 1 and not rig.m_engine.m_is_running()
            rig.m_replug_shifted()
            assert rig.m_pass.m_run() == 1 and rig.m_engine.m_is_running()
        except Exception:
            raise
        finally:
            rig.m_close()

    def test_refresh_reopens_a_lost_mic_that_is_back(self, tmp_path: Path) -> None:
        """The list shows the mic again, so its sound comes back now, not after the next wait."""
        rig = MicReconnectRig(tmp_path)
        try:
            assert self.s_LoseMic(rig)
            rig.m_unplug()
            assert rig.m_pass.m_run() == 1 and not rig.m_engine.m_is_running()
            rig.m_pass.m_run_refresh(self.c_Scan(rig, "shift"))
            assert rig.m_engine.m_is_running() and rig.m_feed_block()
            index = rig.m_engine.m_get_config().m_input_device_index
            assert index is not None
            found = rig.m_discovery.m_find_device_by_index(index).m_get_data()
            assert found is not None and found.m_name == MicReconnectRig.MIC_NAME
        except Exception:
            raise
        finally:
            rig.m_close()

    def test_refresh_with_a_stopped_engine_only_scans(self, tmp_path: Path) -> None:
        """A user who stopped the engine does not get audio back from a device refresh."""
        rig = MicReconnectRig(tmp_path)
        try:
            rig.m_pass.m_run_refresh(self.c_Scan(rig, "same"))
            assert rig.m_engine.m_get_status() == AudioEngineStatus.NOT_INITIATED
            assert rig.m_refresh_calls == 1
        except Exception:
            raise
        finally:
            rig.m_close()

    def test_failed_scan_still_reopens_the_mic(self, tmp_path: Path) -> None:
        """An exception inside the scan reaches the caller, and the mic is reopened anyway."""
        rig = MicReconnectRig(tmp_path)
        try:
            assert rig.m_engine.m_start().m_is_ok() and rig.m_feed_block()
            with pytest.raises(RuntimeError, match="scan failed"):
                rig.m_pass.m_run_refresh(self.c_Scan(rig, "crash"))
            assert rig.m_engine.m_get_status() == AudioEngineStatus.RUNNING
        except Exception:
            raise
        finally:
            rig.m_close()

    def test_failed_switch_without_a_way_back_is_retried(self, tmp_path: Path) -> None:
        """New mic refused and the old one busy: say so, keep waiting and reopen the old one."""
        rig = MicReconnectRig(tmp_path)
        try:
            assert rig.m_engine.m_start().m_is_ok()
            old_config = rig.m_engine.m_get_config()
            old_index = old_config.m_input_device_index
            assert old_index is not None
            refused = rig.m_stack.m_factory.m_fail_device_indices
            refused.update((old_index, 2))

            res = rig.m_engine.m_reconfigure(AudioEngineConfig(m_input_device_index=2))

            assert res.m_is_err()
            assert res.m_get_data() == ReconfigureOutcome.STOPPED
            assert res.m_get_message().startswith(AudioEngineConstants.MSG_ROLLBACK_FAILED)
            assert rig.m_engine.m_get_status() == AudioEngineStatus.INPUT_LOST
            assert rig.m_engine.m_get_config() == old_config
            assert rig.m_pass.m_run() == 1
            assert rig.m_engine.m_get_status() == AudioEngineStatus.INPUT_LOST

            refused.clear()
            assert rig.m_pass.m_run() == 1
            assert rig.m_engine.m_is_running()
            assert rig.m_engine.m_get_config().m_input_device_index == old_index
        except Exception:
            raise
        finally:
            rig.m_close()

    def test_a_crashing_pass_raises(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A pass that fails must not answer 0, or the supervisor never backs off."""
        rig = MicReconnectRig(tmp_path)
        try:

            def Break_Status() -> object:
                """Fail where the pass reads the engine."""
                try:
                    raise OSError("engine gone")
                except Exception:
                    raise
                finally:
                    pass

            monkeypatch.setattr(rig.m_engine, "m_get_status", Break_Status)
            with pytest.raises(RuntimeError, match="engine gone"):
                rig.m_pass.m_run()
        except Exception:
            raise
        finally:
            rig.m_close()

    def test_an_error_while_reopening_fails_the_pass_but_not_a_refresh(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The supervisor hears of the error; a refresh logs it and still brings its list."""
        rig = MicReconnectRig(tmp_path)
        logged: list[BaseException | None] = []
        try:
            assert self.s_LoseMic(rig)
            broken = MagicMock(side_effect=OSError("no such stream"))
            monkeypatch.setattr(rig.m_engine, "m_reopen_input", broken)
            with pytest.raises(RuntimeError, match="no such stream"):
                rig.m_pass.m_run()
            monkeypatch.setattr(
                RuntimeLog, "s_Error", lambda *_args, exc=None, **_fields: logged.append(exc)
            )
            assert rig.m_pass.m_run_refresh(self.c_Scan(rig, "same")).m_is_ok()
            assert [str(exc) for exc in logged] == ["no such stream"]
        except Exception:
            raise
        finally:
            rig.m_close()
