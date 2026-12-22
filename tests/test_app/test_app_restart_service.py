"""AppRestartService: save, stop, start again, in that order, and only once."""

from typing import Any

from tests.support.milestone_plan_loader import MilestonePlanLoader


class TestAppRestartService:
    """Every step is recorded; no process is started or ended."""

    def setup_method(self) -> bool:
        """All steps succeed at first."""
        try:
            self.m_calls: list[str] = []
            self.m_failing: str = ""
            return True
        except Exception:
            raise
        finally:
            pass

    def m_step(self, name: str) -> bool:
        """Record a step."""
        try:
            self.m_calls.append(name)
            return name != self.m_failing
        except Exception:
            raise
        finally:
            pass

    def m_make_service(self) -> Any:
        """Build the service around the recorded steps."""
        try:
            return MilestonePlanLoader.s_Require("M16", "src.app", "AppRestartService")(
                save=lambda: self.m_step("save"),
                stop=lambda: self.m_step("stop"),
                launch=lambda: self.m_step("launch"),
                leave=lambda: self.m_step("leave"),
            )
        except Exception:
            raise
        finally:
            pass

    def test_restart_order(self) -> None:
        """The sound device is free before the new process starts; a second click is ignored."""
        try:
            service = self.m_make_service()
            assert service.m_request_restart("model changed").m_is_ok()
            assert self.m_calls == ["save", "stop", "launch", "leave"]
            assert service.m_request_restart("model changed").m_is_err()
            assert self.m_calls == ["save", "stop", "launch", "leave"]
        except Exception:
            raise
        finally:
            pass

    def test_unsaved_settings_cancel_the_restart(self) -> None:
        """Otherwise the app would come back with the old model."""
        try:
            self.m_failing = "save"
            assert self.m_make_service().m_request_restart("model changed").m_is_err()
            assert self.m_calls == ["save"]
        except Exception:
            raise
        finally:
            pass

    def test_failed_launch_keeps_the_app_open(self) -> None:
        """Without a new process the old one stays, so the user can still reach the app."""
        try:
            self.m_failing = "launch"
            assert self.m_make_service().m_request_restart("model changed").m_is_err()
            assert "leave" not in self.m_calls
        except Exception:
            raise
        finally:
            pass
