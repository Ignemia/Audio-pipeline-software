"""The rules for changing the config of the audio engine, also while it runs."""

from collections.abc import Callable

from src.audio.audio_engine_config import AudioEngineConfig
from src.audio.audio_engine_constants import AudioEngineConstants
from src.audio.engine_config_change.enums import ReconfigureOutcome
from src.audio.enums import AudioEngineStatus
from src.diagnostics import LoggedFailure, RuntimeEventCategory
from src.dsp_core import ServiceResult


class EngineConfigChange:
    """Decides what a new config needs: nothing but the monitor, a wait, or a restart.

    The engine keeps its status, its config and its lock, and holds the lock during a change.
    """

    def __init__(
        self,
        read_status: Callable[[], AudioEngineStatus],
        set_status: Callable[[AudioEngineStatus], bool],
        read_config: Callable[[], AudioEngineConfig],
        set_config: Callable[[AudioEngineConfig], bool],
        switch_monitor: Callable[[AudioEngineConfig], bool],
        prepare_buffers: Callable[[AudioEngineConfig], ServiceResult[bool]],
        is_worker_alive: Callable[[], bool],
        start_engine: Callable[[], ServiceResult[bool]],
        stop_engine: Callable[[], ServiceResult[bool]],
    ) -> None:
        """Bind the rules to the actions of one engine."""
        try:
            self.__m_read_status: Callable[[], AudioEngineStatus] = read_status
            self.__m_set_status: Callable[[AudioEngineStatus], bool] = set_status
            self.__m_read_config: Callable[[], AudioEngineConfig] = read_config
            self.__m_set_config: Callable[[AudioEngineConfig], bool] = set_config
            self.__m_switch_monitor: Callable[[AudioEngineConfig], bool] = switch_monitor
            self.__m_prepare_buffers: Callable[[AudioEngineConfig], ServiceResult[bool]] = (
                prepare_buffers
            )
            self.__m_is_worker_alive: Callable[[], bool] = is_worker_alive
            self.__m_start_engine: Callable[[], ServiceResult[bool]] = start_engine
            self.__m_stop_engine: Callable[[], ServiceResult[bool]] = stop_engine
        except Exception as exc:
            raise RuntimeError(f"Failed initializing EngineConfigChange: {exc}") from exc
        finally:
            pass

    def m_apply(
        self, new_config: AudioEngineConfig, late_config: AudioEngineConfig, is_input_found: bool
    ) -> ServiceResult[ReconfigureOutcome]:
        """Restart with new_config, or with the present one when that fails.

        A restart that has to come later uses late_config.
        Another monitor alone needs no restart: the sent voice and a recording go on.
        While the microphone is lost, the index it had may belong to another one. Then only a
        microphone that was just found, or another one the user chose, is opened.
        """
        try:
            if (valid := new_config.m_validate()).m_is_err():
                return valid.m_as_error(ReconfigureOutcome.REFUSED)
            prev_config = self.__m_read_config()
            status = self.__m_read_status()
            if status == AudioEngineStatus.RUNNING and new_config.m_differs_only_in_monitor(
                prev_config
            ):
                self.__m_switch_monitor(new_config)
                return ServiceResult.s_Ok(
                    ReconfigureOutcome.APPLIED, AudioEngineConstants.MSG_MONITORING_UPDATED
                )
            was_lost = status == AudioEngineStatus.INPUT_LOST
            old_indices = (None, prev_config.m_input_device_index)
            if was_lost and not is_input_found and new_config.m_input_device_index in old_indices:
                self.__m_set_config(new_config)
                return ServiceResult.s_Ok(
                    ReconfigureOutcome.WAITING, AudioEngineConstants.MSG_WAITING_FOR_INPUT
                )
            if not status.m_owes_audio():
                return self.__m_stage(new_config, late_config)
            self.__m_set_status(AudioEngineStatus.RECONFIGURING)  # a lost mic restarts here too
            if (stopped := self.__m_stop_engine()).m_is_err():
                self.__m_set_status(AudioEngineStatus.INPUT_LOST)  # restart still owed (KD-027)
                self.__m_set_config(late_config)
                return stopped.m_as_error(ReconfigureOutcome.DEFERRED)
            return self.__m_restart(new_config, prev_config, was_lost)
        except Exception as exc:
            return LoggedFailure.s_Unexpected(
                exc,
                RuntimeEventCategory.ENGINE,
                AudioEngineConstants.MSG_RECONFIGURE_FAILED,
                data=ReconfigureOutcome.STOPPED,
            )
        finally:
            pass

    def __m_stage(
        self, new_config: AudioEngineConfig, late_config: AudioEngineConfig
    ) -> ServiceResult[ReconfigureOutcome]:
        """Prepare an engine that is off for new_config; its next start uses it."""
        try:
            if self.__m_is_worker_alive():
                self.__m_set_config(late_config)
                return ServiceResult.s_Err(
                    AudioEngineConstants.MSG_WORKER_STUCK, data=ReconfigureOutcome.DEFERRED
                )
            prev_config = self.__m_read_config()
            self.__m_set_status(AudioEngineStatus.RECONFIGURING)
            self.__m_set_config(new_config)
            staged = self.__m_prepare_buffers(new_config)
            self.__m_set_status(AudioEngineStatus.STOPPED)
            if staged.m_is_err():
                self.__m_set_config(prev_config)
                return staged.m_as_error(ReconfigureOutcome.REFUSED)
            return ServiceResult.s_Ok(ReconfigureOutcome.STAGED, AudioEngineConstants.MSG_STAGED)
        except Exception:
            raise
        finally:
            pass

    def __m_restart(
        self, new_config: AudioEngineConfig, prev_config: AudioEngineConfig, was_lost: bool
    ) -> ServiceResult[ReconfigureOutcome]:
        """Start the stopped engine with new_config, else with prev_config.

        After a lost microphone there is no way back: its index may be that of another one.
        """
        try:
            self.__m_set_config(new_config)
            if (started := self.__m_start_engine()).m_is_ok():
                return ServiceResult.s_Ok(
                    ReconfigureOutcome.APPLIED, AudioEngineConstants.MSG_RECONFIGURED
                )
            self.__m_set_config(prev_config)
            outcome, reason = ReconfigureOutcome.STOPPED, AudioEngineConstants.MSG_FOUND_NOT_OPENED
            if not was_lost:
                reason = AudioEngineConstants.MSG_ROLLBACK_FAILED
                if self.__m_start_engine().m_is_ok():
                    outcome = ReconfigureOutcome.ROLLED_BACK
                    reason = AudioEngineConstants.MSG_ROLLBACK
            if outcome == ReconfigureOutcome.STOPPED:
                self.__m_set_status(AudioEngineStatus.INPUT_LOST)  # still owed (KD-027)
            return ServiceResult.s_Err(f"{reason}: {started.m_get_message()}", data=outcome)
        except Exception:
            raise
        finally:
            pass
