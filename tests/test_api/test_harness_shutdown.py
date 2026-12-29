"""A part that does not end fails the test that used it, and the other parts still stop."""

from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from src.app.launcher_constants import LauncherConstants
from src.dsp_core import ServiceResult
from tests.support.api_harness import ApiHarness
from tests.support.output_routing_rig import OutputRoutingRig


class TestHarnessShutdown:
    """The test harnesses collect what the parts answer to their stop, as the app does."""

    @staticmethod
    def c_Stuck(stop: Callable[[], Any], raises: bool) -> Callable[[], ServiceResult[bool]]:
        """Stop for real, then report that the part did not end."""
        try:

            def c_Run() -> ServiceResult[bool]:
                """End the part and answer as one that still runs."""
                try:
                    stop()
                    if raises:
                        raise RuntimeError("still running")
                    return ServiceResult.s_Err("still running", data=False)
                except RuntimeError:
                    raise
                finally:
                    pass

            return c_Run
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("raises", [False, True])
    def test_a_stuck_engine_fails_the_shutdown_of_the_api_harness(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        logged_failures: list[str],
        raises: bool,
    ) -> None:
        """The failure is named, and what comes after the engine is stopped all the same."""
        try:
            harness = ApiHarness(tmp_path / "cfg", tmp_path / "rec")
            monkeypatch.setattr(
                harness.m_engine, "m_stop", self.c_Stuck(harness.m_engine.m_stop, raises)
            )
            told = LauncherConstants.MSG_INNER_ERROR if raises else "still running"
            with pytest.raises(AssertionError, match=f"engine .{told}"):
                harness.m_shutdown()
            assert any("still running" in line for line in logged_failures)
            assert harness.m_output_routing.m_is_shut_down()
        except Exception:
            raise
        finally:
            pass

    def test_a_stuck_engine_fails_the_close_of_the_routing_rig(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The rig stops its engine and routing and reports the one that did not end."""
        try:
            rig = OutputRoutingRig()
            monkeypatch.setattr(
                rig.m_engine, "m_stop", self.c_Stuck(rig.m_engine.m_stop, False)
            )
            with pytest.raises(AssertionError, match="still running"):
                rig.m_close()
            assert rig.m_routing.m_is_shut_down()
        except Exception:
            raise
        finally:
            pass
