"""The window rests while nothing happens, and shows news at once."""

import sys
import threading
import time
from collections.abc import Iterator
from typing import Any

import pytest

from tests.support.desktop_script import DesktopScript
from tools.desktop_ui.desktop_loop import DesktopLoop
from tools.desktop_ui.desktop_theme import DesktopTheme
from tools.desktop_ui.quiet_start import QuietStart
from tools.vad_training.torch_module_host import TorchModuleHost

pytest.importorskip("dearpygui")
pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="Windows only")


class TestDesktopLoop:
    """An empty window."""

    def test_rests_and_wakes(self) -> None:
        """At most 5 pictures a second without news; news of another thread is drawn at once."""
        try:
            pictures: list[float] = []
            waited: list[float] = []
            counted: list[int] = []
            loop = DesktopLoop(drawn=lambda _: pictures.append(time.perf_counter()))

            def Watch() -> bool:
                """Count for two seconds, then bring news three times."""
                time.sleep(DesktopLoop.CALM_AFTER_SECONDS + 1.0)
                before = len(pictures)
                time.sleep(2.0)
                counted.append(len(pictures) - before)
                for _ in range(3):
                    time.sleep(0.45)
                    before, asked = len(pictures), time.perf_counter()
                    loop.m_wake()
                    while len(pictures) == before and time.perf_counter() - asked < 2.0:
                        time.sleep(0.001)
                    waited.append(time.perf_counter() - asked)
                return loop.m_stop()

            threading.Thread(target=Watch, daemon=True).start()
            assert loop.m_run("rests", (300, 260), lambda: True) == 0
            assert 0 < counted[0] <= 2 * DesktopLoop.CALM_PICTURES + 1
            assert sorted(waited)[1] < 0.12, "it did not wait for the next calm picture"
        except Exception:
            raise
        finally:
            pass

    def test_a_failing_callback_ends_nothing(self) -> None:
        """The window goes on and says what was wrong; callbacks get what they can take."""
        try:
            ui, problems, given = TorchModuleHost().m_require(DesktopTheme.LIBRARY), [], []
            items: dict[str, int] = {}
            loop = DesktopLoop(problem=problems.append)

            def Build() -> bool:
                """Two buttons."""
                with ui.window(pos=(0, 0), width=280, height=200):
                    items["bad"] = ui.add_button(label="bad", callback=lambda: int("no number"))
                    items["good"] = ui.add_button(
                        label="good", user_data=7,
                        callback=lambda _sender, _value, data: given.append(data))
                return True

            def Steps(script: DesktopScript) -> Iterator[Any]:
                """Press both."""
                yield
                yield from script.m_mouse(script.m_point(items["bad"]))
                yield from script.m_mouse(script.m_point(items["good"]))

            script = DesktopScript(loop, Steps)
            assert loop.m_run("goes on", (300, 260), Build) == 0 and script.m_check()
            assert len(problems) == 1 and problems[0].startswith("ValueError") and given == [7]
        except Exception:
            raise
        finally:
            pass

    def test_another_scale(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """On a screen with another scale everything is made again in that size."""
        try:
            scales = [1.0]
            built: list[float] = []
            monkeypatch.setattr(QuietStart, "s_SetAware", lambda: 1.0)
            monkeypatch.setattr(QuietStart, "s_Scale", lambda _: scales[0])
            loop = DesktopLoop()

            def Build() -> bool:
                """Note the scale."""
                built.append(loop.m_theme.m_scale)
                return True

            def Steps(script: DesktopScript) -> Iterator[Any]:
                """Move to a screen with 150 %."""
                yield
                wide = script.m_ui.get_viewport_client_width()
                scales[0] = 1.5
                for _ in range(4):
                    yield
                assert script.m_ui.get_viewport_client_width() == round(1.5 * wide)
                assert loop.m_theme.m_px(10) == 15

            script = DesktopScript(loop, Steps)
            assert loop.m_run("scale", (300, 260), Build, least=(200, 200)) == 0
            assert script.m_check()
            assert built == [1.0, 1.5]
        except Exception:
            raise
        finally:
            pass
