"""The pages behave on Dear PyGui as on customtkinter: the same tests pass."""

import sys

import pytest

from tests.support.page_layer import PageLayer

for needed in ("dearpygui", "customtkinter", "neat", "torch"):
    pytest.importorskip(needed)
pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="Windows only")


class TestPages:
    """Each file runs in a process of its own."""

    @pytest.mark.parametrize("name", [
        "batch_view", "goal_rewards", "legacy_models", "no_scrolling", "rating_panel",
        "size_rule", "specialist_studio", "split_sliders", "stage_pause", "undo",
        "evaluation_change", "network_stats", "network_restart", "activity_bar",
    ])
    def test_same_tests_pass(self, name: str) -> None:
        """What today's window is checked for holds here too."""
        try:
            last = PageLayer.s_Run(f"tests/test_tools/test_{name}.py")
            assert "passed" in last and "skipped" not in last, last
        except Exception:
            raise
        finally:
            pass

    def test_trait_viewer(self) -> None:
        """Traits are picked and closed by clicks on this layer too, which the app uses."""
        try:
            last = PageLayer.s_Run("tests/test_tools/test_traits.py", "-k", "in_the_window")
            assert "passed" in last and "skipped" not in last, last
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("name", ["use_window", "use_sizes"])
    def test_window(self, name: str) -> None:
        """The whole window: with the mouse and the keys, and in other sizes."""
        try:
            last = PageLayer.s_Run(f"tests/support/{name}/{name}.py", "-o", "python_classes=Use*")
            assert "passed" in last and "skipped" not in last, last
        except Exception:
            raise
        finally:
            pass
