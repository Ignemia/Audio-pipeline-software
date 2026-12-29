"""The denoise supervisor as the app builds it: its own restart steps, warning and thread."""

import threading
from typing import Any

import pytest

from src.app import (
    AppRestartConstants,
    AppRestartService,
    DenoiseSupervisor,
    GameWarningConstants,
    MainEntryPoint,
    RunningGameDetector,
)
from src.app.main_entry_point import main_entry_point
from src.config import SettingsDocumentEditor
from src.dsp_core import NodeIds, ServiceResult
from src.dsp_nodes.denoise import DenoiseEngineId, DenoiseParamKeys
from tests.support.denoise_harness import DenoiseHarness
from tests.support.fake_denoise_engine import FakeDenoiseEngine
from tests.support.fake_denoise_engine_factory import FakeDenoiseEngineFactory
from tests.support.fake_game_warning_window import FakeGameWarningWindow
from tests.support.fake_supervised_app import FakeSupervisedApp


class TestDenoiseSupervisorWiring:
    """Only the new process, the look for a game and the window are replaced."""

    WAIT_S: float = 10.0  # a loaded machine is slow; a good run needs milliseconds

    @pytest.fixture(autouse=True)
    def m_prepare(self, monkeypatch: pytest.MonkeyPatch) -> bool:
        """DPDFNet-8 is loaded, no game runs, and each step writes its name down."""
        try:
            self.m_steps: list[str] = []
            self.m_can_launch: bool = True
            self.m_looks: int = 0
            self.m_looked: threading.Event = threading.Event()
            self.m_factory: FakeDenoiseEngineFactory = FakeDenoiseEngineFactory(
                FakeDenoiseEngine()
            )
            self.m_use_app(monkeypatch)
            monkeypatch.setattr(GameWarningConstants, "POLL_INTERVAL_S", 0.005)
            monkeypatch.setattr(AppRestartService, "s_CanLaunch", lambda: self.m_can_launch)
            monkeypatch.setattr(AppRestartService, "s_Launch", lambda: self.m_note("launched"))
            monkeypatch.setattr(main_entry_point, "GameWarningWindow", FakeGameWarningWindow)
            monkeypatch.setattr(
                main_entry_point,
                "RunningGameDetector",
                lambda: RunningGameDetector(probe=self.m_look),
            )
            return True
        except Exception:
            raise
        finally:
            pass

    def m_use_app(self, monkeypatch: pytest.MonkeyPatch) -> bool:
        """Build the app around a node of the factory and watch its saves and stops."""
        try:
            self.m_node = DenoiseHarness.s_Make(self.m_factory)
            self.m_app: FakeSupervisedApp = FakeSupervisedApp(self.m_node)
            flush, stop = self.m_app.m_store.m_flush_now, self.m_app.m_stop_parts

            def flush_noted() -> ServiceResult[bool]:
                """Save and note it."""
                try:
                    self.m_note("saved")
                    return flush()
                except Exception:
                    raise
                finally:
                    pass

            def stop_noted() -> ServiceResult[bool]:
                """Stop and note it."""
                try:
                    self.m_note("stopped")
                    return stop()
                except Exception:
                    raise
                finally:
                    pass

            monkeypatch.setattr(self.m_app.m_store, "m_flush_now", flush_noted)
            monkeypatch.setattr(self.m_app, "m_stop_parts", stop_noted)
            return True
        except Exception:
            raise
        finally:
            pass

    def m_note(self, step: str) -> bool:
        """Record one step and report success."""
        try:
            self.m_steps.append(step)
            return True
        except Exception:
            raise
        finally:
            pass

    def m_look(self) -> bool:
        """Count one look for a game; none runs."""
        try:
            self.m_looks += 1
            self.m_looked.set()
            return False
        except Exception:
            raise
        finally:
            pass

    def m_build(self) -> DenoiseSupervisor:
        """Build it with the code of the app."""
        try:
            launcher: Any = self.m_app
            return MainEntryPoint.c_BuildSupervisor(launcher, True)
        except Exception:
            raise
        finally:
            pass

    def m_save_choice(self, model: DenoiseEngineId) -> bool:
        """Save another model, like Apply in the settings, and forget the steps so far."""
        try:
            params: dict[str, object] = {DenoiseParamKeys.MODEL: model.value}
            store = self.m_app.m_get_state_store()
            assert store.m_update_document(
                lambda document: SettingsDocumentEditor.s_ChangeNode(
                    document, NodeIds.DENOISE, params=params
                )
            ).m_is_ok()
            self.m_steps.clear()
            return True
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Threads() -> set[threading.Thread]:
        """Return the live supervisor threads."""
        try:
            name = AppRestartConstants.SUPERVISOR_THREAD_NAME
            return {thread for thread in threading.enumerate() if thread.name == name}
        except Exception:
            raise
        finally:
            pass

    def test_restart_saves_then_stops_then_launches(self) -> None:
        """Another order loses the choice or finds the port and the microphone taken."""
        try:
            supervisor = self.m_build()
            self.m_save_choice(DenoiseEngineId.DPDFNET_2)
            assert supervisor.m_tick()
            assert self.m_steps == ["saved", "stopped", "launched"]
            assert self.m_app.m_stops == 1
        except Exception:
            raise
        finally:
            pass

    def test_restart_waits_for_a_recording_or_a_download(self) -> None:
        """Nothing is cut off, the panel says what it waits for, and then it restarts by itself."""
        try:
            supervisor = self.m_build()
            self.m_save_choice(DenoiseEngineId.DPDFNET_2)
            self.m_app.m_busy_reason = "The app restarts when the recording has ended"
            assert not supervisor.m_tick() and not supervisor.m_tick()
            assert self.m_steps == []
            problem = self.m_node.m_publish_denoise_status().m_restart_problem
            assert problem == self.m_app.m_busy_reason
            self.m_app.m_busy_reason = ""
            assert supervisor.m_tick()
            assert self.m_steps == ["saved", "stopped", "launched"]
        except Exception:
            raise
        finally:
            pass

    def test_app_that_cannot_start_itself_again_stays(self) -> None:
        """Nothing is stopped, and the panel says why the model did not change."""
        try:
            self.m_can_launch = False
            supervisor = self.m_build()
            self.m_save_choice(DenoiseEngineId.DPDFNET_2)
            assert not supervisor.m_tick()
            assert self.m_steps == [] and self.m_app.m_is_running()
            problem = self.m_node.m_publish_denoise_status().m_restart_problem
            assert problem == AppRestartConstants.MSG_CANNOT_LAUNCH
        except Exception:
            raise
        finally:
            pass

    def test_no_look_for_a_game_before_a_model_runs(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A game seen while the model loads would count as known, and no warning would come."""
        try:
            engine, self.m_factory.m_engine = self.m_factory.m_engine, None
            self.m_use_app(monkeypatch)
            supervisor = self.m_build()
            supervisor.m_tick()
            assert self.m_looks == 0
            self.m_factory.m_engine = engine
            assert self.m_node.m_load_engine().m_is_ok()
            supervisor.m_tick()
            assert self.m_looks == 1
        except Exception:
            raise
        finally:
            pass

    def test_thread_waits_for_the_app_and_ends_after_the_stop(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """It is started before the app and must not keep the process alive."""
        is_up = threading.Event()
        asked = threading.Semaphore(0)

        def is_running() -> bool:
            """Say whether the app is up and count the question."""
            try:
                asked.release()
                return is_up.is_set()
            except Exception:
                raise
            finally:
                pass

        monkeypatch.setattr(self.m_app, "m_is_running", is_running)
        supervisor = self.m_build()
        before = self.c_Threads()
        try:
            assert supervisor.m_start()
            (thread,) = self.c_Threads() - before
            for _ in range(3):
                assert asked.acquire(timeout=self.WAIT_S)
            assert self.m_looks == 0
            is_up.set()
            assert self.m_looked.wait(self.WAIT_S)
            assert supervisor.m_stop()
            assert supervisor.m_wait_until_ended()
            assert not thread.is_alive()
        except Exception:
            raise
        finally:
            supervisor.m_stop()

    def test_thread_restarts_the_app_once_and_ends_itself(self) -> None:
        """The old process can only end when this thread has left."""
        supervisor = self.m_build()
        before = self.c_Threads()
        try:
            self.m_save_choice(DenoiseEngineId.DPDFNET_2)
            assert supervisor.m_start()
            for thread in self.c_Threads() - before:
                thread.join(self.WAIT_S)
                assert not thread.is_alive()
            assert self.m_steps == ["saved", "stopped", "launched"]
        except Exception:
            raise
        finally:
            supervisor.m_stop()
