"""Game-start warning: once per game, only for demanding models, and its three buttons."""

from typing import Any

from src.dsp_nodes.denoise import DenoiseEngineId
from tests.support.fake_game_warning_window import FakeGameWarningWindow
from tests.support.milestone_plan_loader import MilestonePlanLoader

WARNING = (
    "You are running a GPU demanding AI denoise model, your game performance might take a hit."
)


class TestGameWarning:
    """A scripted game, a fake window, recorded actions."""

    def setup_method(self) -> bool:
        """Start without a game, with DPDFNet-8 loaded and warnings on."""
        try:
            self.m_game: bool = False
            self.m_engine: DenoiseEngineId = DenoiseEngineId.DPDFNET_8
            self.m_enabled: bool = True
            self.m_calls: list[str] = []
            self.m_window: FakeGameWarningWindow = FakeGameWarningWindow()
            return True
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_App(name: str) -> Any:
        """Return a planned src.app symbol or skip."""
        try:
            return MilestonePlanLoader.s_Require("M16", "src.app", name)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Broken() -> bool:
        """Fail like a refused Windows call."""
        try:
            raise OSError("access denied")
        except Exception:
            raise
        finally:
            pass

    def m_disable(self) -> bool:
        """Store "Don't warn me again"."""
        try:
            self.m_enabled = False
            self.m_calls.append("disable")
            return True
        except Exception:
            raise
        finally:
            pass

    def m_use_smaller(self) -> bool:
        """Record the switch to the smaller model."""
        try:
            self.m_calls.append("smaller")
            return True
        except Exception:
            raise
        finally:
            pass

    def m_make_service(self) -> Any:
        """Build the coordinator around the scripted parts."""
        try:
            return self.c_App("GameWarningService")(
                detector=self.c_App("RunningGameDetector")(probe=lambda: self.m_game),
                policy=self.c_App("GameWarningPolicy")(),
                window=self.m_window,
                engine=lambda: self.m_engine,
                enabled=lambda: self.m_enabled,
                disable_warning=self.m_disable,
                use_smaller_model=self.m_use_smaller,
            )
        except Exception:
            raise
        finally:
            pass

    def test_detector_reports_a_start_once(self) -> None:
        """NONE, STARTED once, RUNNING, NONE, and STARTED again for the next game."""
        try:
            state = self.c_App("GameSessionState")
            detector = self.c_App("RunningGameDetector")(probe=lambda: self.m_game)
            seen = []
            for game in (False, True, True, True, False, True):
                self.m_game = game
                seen.append(detector.m_poll())
            assert seen == [
                state.NONE,
                state.STARTED,
                state.RUNNING,
                state.RUNNING,
                state.NONE,
                state.STARTED,
            ]
        except Exception:
            raise
        finally:
            pass

    def test_broken_probe_means_no_game(self) -> None:
        """A failing Windows call neither raises nor warns."""
        try:
            detector = self.c_App("RunningGameDetector")(probe=self.c_Broken)
            assert detector.m_poll() == self.c_App("GameSessionState").NONE
        except Exception:
            raise
        finally:
            pass

    def test_warns_once_per_game_for_demanding_models(self) -> None:
        """One warning per game for Inworld and DPDFNet-8, none for DPDFNet-2 or when off."""
        try:
            for engine, enabled, expected in (
                (DenoiseEngineId.INWORLD, True, 2),
                (DenoiseEngineId.DPDFNET_8, True, 2),
                (DenoiseEngineId.DPDFNET_2, True, 0),
                (DenoiseEngineId.DPDFNET_2_CPU, True, 0),
                (DenoiseEngineId.INWORLD, False, 0),
            ):
                self.m_window = FakeGameWarningWindow()
                self.m_engine = engine
                self.m_enabled = enabled
                self.m_game = False
                service = self.m_make_service()
                for game in (False, True, True, True, False, False, True, True):
                    self.m_game = game
                    service.m_tick()
                assert self.m_window.m_messages == [WARNING] * expected
        except Exception:
            raise
        finally:
            pass

    def test_window_closes_with_the_game(self) -> None:
        """Nobody has to dismiss a warning about a game that has ended."""
        try:
            service = self.m_make_service()
            self.m_game = True
            service.m_tick()
            assert self.m_window.m_is_open
            self.m_game = False
            service.m_tick()
            assert not self.m_window.m_is_open
        except Exception:
            raise
        finally:
            pass

    def test_warning_actions(self) -> None:
        """Dismiss only closes; the others also act, exactly once; no action runs by itself."""
        try:
            action = self.c_App("GameWarningAction")
            for button, expected in (
                (action.DISMISS, []),
                (action.NEVER_AGAIN, ["disable"]),
                (action.SMALLER_MODEL, ["smaller"]),
            ):
                self.setup_method()
                service = self.m_make_service()
                self.m_game = True
                service.m_tick()
                assert self.m_calls == []
                assert self.m_window.m_press(button)
                assert not self.m_window.m_is_open and self.m_calls == expected
                service.m_tick()
                assert len(self.m_window.m_messages) == 1
        except Exception:
            raise
        finally:
            pass
