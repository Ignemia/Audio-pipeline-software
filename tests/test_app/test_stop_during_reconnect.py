"""The stop of the app while a reconnect pass opens the microphone."""

import threading
from pathlib import Path

import pytest

from src.audio import AudioEngineConfig, AudioEngineStatus, ReconfigureOutcome, ReconnectSupervisor
from src.dsp_core import ServiceResult
from tests.support.launcher_rig import LauncherRig


class TestStopDuringReconnect:
    """A pass can take longer than the stop waits for it: a device scan is slow."""

    def test_the_microphone_does_not_stay_open(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """After a restart the old process would keep it from the new one."""
        rig = LauncherRig(tmp_path, monkeypatch)
        launcher, engine = rig.m_launcher, rig.m_launcher.m_get_audio_engine()
        rig.m_streams.m_fail_device_indices = set(range(20))
        prepared: list[bool] = []  # one entry once the pass has set the microphone it found
        is_opening, is_stopped = threading.Event(), threading.Event()
        is_start_owed, stop_engine = engine.m_is_start_owed, engine.m_stop
        reopen_input = engine.m_reopen_input
        stop_supervisor = ReconnectSupervisor.m_stop

        def Note_Reopen(config: AudioEngineConfig) -> ServiceResult[ReconfigureOutcome]:
            """Set the microphone, which no longer refuses."""
            try:
                rig.m_streams.m_fail_device_indices = set()
                return reopen_input(config)
            except Exception:
                raise
            finally:
                prepared.append(True)

        def Answer_Late() -> bool:
            """The pass learns that a start is owed just before the app stops the engine."""
            try:
                is_owed = is_start_owed()
                if is_owed and prepared:
                    is_opening.set()
                    assert is_stopped.wait(rig.WAIT_S)
                return is_owed
            except Exception:
                raise
            finally:
                pass

        def Stop_Engine() -> ServiceResult[bool]:
            """Let the pass go on once the engine is stopped."""
            try:
                return stop_engine()
            except Exception:
                raise
            finally:
                is_stopped.set()

        try:
            monkeypatch.setattr(
                ReconnectSupervisor, "m_stop", lambda supervisor: stop_supervisor(supervisor, 0.01)
            )
            assert launcher.m_start().m_is_ok()
            assert is_start_owed()
            monkeypatch.setattr(engine, "m_is_start_owed", Answer_Late)
            monkeypatch.setattr(engine, "m_reopen_input", Note_Reopen)
            monkeypatch.setattr(engine, "m_stop", Stop_Engine)
            assert is_opening.wait(rig.WAIT_S)
            launcher.m_stop()
            assert engine.m_get_status() == AudioEngineStatus.STOPPED
        except Exception:
            raise
        finally:
            is_stopped.set()
            launcher.m_stop()
