"""DenoiseSupervisor: only a saved model change restarts the app, and only once per choice."""

from typing import Any

import pytest

from src.app import (
    AppRestartConstants,
    AppRestartService,
    DenoiseNodeLookup,
    DenoiseSupervisor,
    GameWarningActions,
    GameWarningPolicy,
    GameWarningService,
    ModelChangeRestarter,
    RunningGameDetector,
)
from src.config import SettingsDocumentEditor
from src.diagnostics import RuntimeLog
from src.dsp_graph import AudioGraphService
from src.dsp_nodes.denoise import DenoiseEngineId, DenoiseParamKeys
from tests.support.denoise_harness import DenoiseHarness
from tests.support.fake_denoise_engine import FakeDenoiseEngine
from tests.support.fake_denoise_engine_factory import FakeDenoiseEngineFactory
from tests.support.fake_game_warning_window import FakeGameWarningWindow
from tests.support.fake_supervised_app import FakeSupervisedApp
from tests.support.stub_model_asset_locator import StubModelAssetLocator


class TestDenoiseSupervisor:
    """DPDFNet-8 is loaded; restarts are recorded, no process starts."""

    def setup_method(self) -> bool:
        """Load the engine Automatic stands for."""
        try:
            self.m_launches: int = 0
            self.m_launch_ok: bool = True
            self.m_node: Any = DenoiseHarness.s_Make(FakeDenoiseEngineFactory(FakeDenoiseEngine()))
            self.m_app: Any = FakeSupervisedApp(self.m_node)
            return True
        except Exception:
            raise
        finally:
            pass

    def m_launch(self) -> bool:
        """Record a start of the new process."""
        try:
            self.m_launches += 1
            return self.m_launch_ok
        except Exception:
            raise
        finally:
            pass

    def m_make(self, can_restart: bool = True) -> DenoiseSupervisor:
        """Build the supervisor around recorded restart steps."""
        try:
            warning = GameWarningService(
                detector=RunningGameDetector(probe=lambda: False),
                policy=GameWarningPolicy(),
                window=FakeGameWarningWindow(),
                is_demanding=lambda: False,
                is_warning_enabled=lambda: True,
                disable_warning=lambda: True,
                use_smaller_model=lambda: True,
            )
            steps = AppRestartService(
                save=lambda: True, stop=lambda: True, launch=self.m_launch, leave=lambda: True
            )
            graph, store = self.m_app.m_get_graph(), self.m_app.m_get_state_store()
            restarter = ModelChangeRestarter(graph, store, steps, can_restart)
            return DenoiseSupervisor(
                DenoiseNodeLookup(graph), restarter, warning, self.m_app.m_is_running
            )
        except Exception:
            raise
        finally:
            pass

    def m_choose(self, model: DenoiseEngineId, saved: bool) -> bool:
        """Set the model on the live node and, when saved, in the settings."""
        try:
            params: dict[str, object] = {DenoiseParamKeys.MODEL: model.value}
            assert self.m_node.m_apply_parameter_batch(params).m_is_ok()
            if saved:
                store = self.m_app.m_get_state_store()
                assert store.m_update_document(
                    lambda document: SettingsDocumentEditor.s_ChangeNode(
                        document, "denoise", params=params
                    )
                ).m_is_ok()
            return True
        except Exception:
            raise
        finally:
            pass

    def test_saved_change_restarts_and_preview_does_not(self) -> None:
        """An open popup previews its choice on the live node; that must not restart the app."""
        try:
            supervisor = self.m_make()
            assert not supervisor.m_tick()
            self.m_choose(DenoiseEngineId.DPDFNET_2, saved=False)
            assert not supervisor.m_tick() and self.m_launches == 0
            self.m_choose(DenoiseEngineId.DPDFNET_2, saved=True)
            assert supervisor.m_tick() and self.m_launches == 1
        except Exception:
            raise
        finally:
            pass

    def test_same_model_by_name_does_not_restart(self) -> None:
        """Automatic already runs DPDFNet-8, so choosing it by name changes nothing."""
        try:
            self.m_choose(DenoiseEngineId.DPDFNET_8, saved=True)
            assert not self.m_make().m_tick() and self.m_launches == 0
        except Exception:
            raise
        finally:
            pass

    def test_failed_restart_is_tried_once_until_the_choice_is_dropped(
        self, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """Otherwise the app would try again every two seconds; the console says why it is gone."""
        try:
            self.m_launch_ok = False
            supervisor = self.m_make()
            self.m_choose(DenoiseEngineId.DPDFNET_2, saved=True)
            assert not supervisor.m_tick() and not supervisor.m_tick()
            assert self.m_launches == 1
            assert capsys.readouterr().err.count(AppRestartConstants.MSG_NOT_LAUNCHED) == 1
            problem = self.m_node.m_get_denoise_status().m_restart_problem
            assert problem == AppRestartConstants.MSG_NOT_LAUNCHED
            self.m_choose(DenoiseEngineId.DPDFNET_8, saved=True)
            assert not supervisor.m_tick()
            assert self.m_node.m_get_denoise_status().m_restart_problem == ""
            self.m_choose(DenoiseEngineId.DPDFNET_2, saved=True)  # chosen anew
            assert not supervisor.m_tick() and self.m_launches == 2
            problem = self.m_node.m_get_denoise_status().m_restart_problem
            assert problem == AppRestartConstants.MSG_NOT_LAUNCHED
        except Exception:
            raise
        finally:
            pass

    def test_unsaved_sessions_never_restart(self) -> None:
        """With --no-persist the new process would not know the choice."""
        try:
            self.m_choose(DenoiseEngineId.DPDFNET_2, saved=True)
            assert not self.m_make(can_restart=False).m_tick() and self.m_launches == 0
            problem = self.m_node.m_get_denoise_status().m_restart_problem
            assert problem == AppRestartConstants.MSG_NOT_SAVING
        except Exception:
            raise
        finally:
            pass

    def m_use_game_card(self) -> bool:
        """Rebuild the app around Inworld on the card the game uses."""
        try:
            factory = FakeDenoiseEngineFactory(
                FakeDenoiseEngine(), DenoiseEngineId.INWORLD, FakeDenoiseEngineFactory.GAME_CARD
            )
            self.m_node = DenoiseHarness.s_Make(factory)
            self.m_app = FakeSupervisedApp(self.m_node)
            return True
        except Exception:
            raise
        finally:
            pass

    def test_warning_buttons_store_their_choice(self) -> None:
        """Smaller model saves FastEnhancer-S when it is here, else the processor; then restart."""
        try:
            for installed, model, device in (
                (("fastenhancer_s",), "fastenhancer_s", "auto"),
                ((), "auto", "cpu"),
            ):
                self.m_launches = 0
                self.m_use_game_card()
                supervisor = self.m_make()
                store = self.m_app.m_get_state_store()
                graph = self.m_app.m_get_graph()
                buttons = GameWarningActions(graph, store, StubModelAssetLocator(installed))
                assert buttons.m_disable_warning()
                settings = store.m_get_document_snapshot().m_get_global_settings()
                assert not settings.m_is_game_warning_enabled()
                assert buttons.m_use_smaller_model()
                saved = store.m_get_document_snapshot().m_get_nodes()["denoise"].m_get_params()
                assert saved[DenoiseParamKeys.MODEL] == model
                assert saved.get(DenoiseParamKeys.DEVICE, "auto") == device
                assert supervisor.m_tick() and self.m_launches == 1
        except Exception:
            raise
        finally:
            pass

    def test_warning_reads_the_model_the_card_and_the_switch(self) -> None:
        """Were one of the answers always False, nobody would ever see a warning."""
        try:
            for engine, place, expected in (
                (DenoiseEngineId.INWORLD, FakeDenoiseEngineFactory.GAME_CARD, True),
                (DenoiseEngineId.FASTENHANCER_S, FakeDenoiseEngineFactory.GAME_CARD, False),
                (DenoiseEngineId.INWORLD, FakeDenoiseEngineFactory.PROCESSOR, False),
            ):
                factory = FakeDenoiseEngineFactory(FakeDenoiseEngine(), engine, place)
                app = FakeSupervisedApp(DenoiseHarness.s_Make(factory))
                buttons = GameWarningActions(app.m_get_graph(), app.m_get_state_store())
                assert buttons.m_is_demanding_beside_games() is expected, (engine, place)
            without_node = GameWarningActions(AudioGraphService(), app.m_get_state_store())
            assert without_node.m_is_demanding_beside_games() is False

            assert buttons.m_is_warning_enabled() is True
            assert buttons.m_disable_warning()
            assert buttons.m_is_warning_enabled() is False
        except Exception:
            raise
        finally:
            pass

    def test_an_unreadable_saved_choice_is_logged_once(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The panel promises a restart; the log must say why it never comes."""
        try:
            logged: list[str] = []
            monkeypatch.setattr(
                RuntimeLog, "s_Error", lambda message, *_args, **_kwargs: logged.append(message)
            )
            monkeypatch.setattr(
                self.m_app.m_get_state_store(), "m_get_document_snapshot", self.c_Unreadable
            )
            supervisor = self.m_make()
            assert not supervisor.m_tick() and not supervisor.m_tick()
            assert logged == ["The saved denoise choice could not be read"]
        except Exception:
            raise
        finally:
            pass

    def test_a_read_error_keeps_the_refused_choice_and_its_reason(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """One bad read must not start the refused restart a second time."""
        try:
            self.m_launch_ok = False
            supervisor = self.m_make()
            self.m_choose(DenoiseEngineId.DPDFNET_2, saved=True)
            assert not supervisor.m_tick() and self.m_launches == 1
            store = self.m_app.m_get_state_store()
            with monkeypatch.context() as patch:
                patch.setattr(store, "m_get_document_snapshot", self.c_Unreadable)
                assert not supervisor.m_tick()
                problem = self.m_node.m_get_denoise_status().m_restart_problem
                assert problem == AppRestartConstants.MSG_NOT_LAUNCHED
            assert not supervisor.m_tick() and self.m_launches == 1
        except Exception:
            raise
        finally:
            pass

    def test_a_choice_that_stays_unreadable_is_explained(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The restart waits for a good read; until then the panel says so, and only if needed."""
        try:
            supervisor = self.m_make()
            store = self.m_app.m_get_state_store()
            with monkeypatch.context() as patch:
                patch.setattr(store, "m_get_document_snapshot", self.c_Unreadable)
                assert not supervisor.m_tick()
                assert self.m_node.m_get_denoise_status().m_restart_problem == ""
                self.m_choose(DenoiseEngineId.DPDFNET_2, saved=False)
                assert not supervisor.m_tick() and self.m_launches == 0
                problem = self.m_node.m_get_denoise_status().m_restart_problem
                assert problem == AppRestartConstants.MSG_CHOICE_UNREADABLE
            self.m_choose(DenoiseEngineId.DPDFNET_2, saved=True)
            assert supervisor.m_tick() and self.m_launches == 1
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Unreadable() -> object:
        """Fail like a broken settings store."""
        try:
            raise OSError("settings unreadable")
        except Exception:
            raise
        finally:
            pass

    def test_node_says_which_loaded_model_is_demanding(self) -> None:
        """Only Inworld and FastEnhancer-M are heavy enough for the game warning."""
        try:
            for engine, expected in (
                (DenoiseEngineId.INWORLD, True),
                (DenoiseEngineId.FASTENHANCER_M, True),
                (DenoiseEngineId.FASTENHANCER_S, False),
            ):
                factory = FakeDenoiseEngineFactory(FakeDenoiseEngine(), engine)
                assert DenoiseHarness.s_Make(factory).m_is_demanding() is expected, engine
        except Exception:
            raise
        finally:
            pass

    def test_node_knows_the_card_of_the_game(self) -> None:
        """T-16004-04: only a model beside the game counts for warning and priority."""
        try:
            assert not self.m_node.m_is_on_game_card()
            assert self.m_node.m_get_denoise_status().m_on_game_card is False
            self.m_use_game_card()
            assert self.m_node.m_is_on_game_card()
            assert self.m_node.m_get_denoise_status().m_device == "gpu-game"
        except Exception:
            raise
        finally:
            pass
