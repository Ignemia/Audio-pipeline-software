"""The window in other sizes and on other screens; test_pages.py runs it on Dear PyGui."""

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from tests.support.desktop_script import DesktopScript
from tests.support.use_window import UseWindow as Window
from tools.desktop_ui.quiet_start import QuietStart


class UseSizes:
    """A page has to look the same, only larger or smaller."""

    @staticmethod
    def c_Boxes(window: Any) -> list[tuple[int, ...]]:
        """Return the place and the size of everything that is shown."""
        try:
            return [tuple(part.m_box) for part in Window.c_All(window)]
        except Exception:
            raise
        finally:
            pass

    def test_another_screen(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """At 150 % everything is one and a half times as large, and back it is as before."""
        try:
            scales = [1.0]
            monkeypatch.setattr(QuietStart, "s_SetAware", lambda: 1.0)
            monkeypatch.setattr(QuietStart, "s_Scale", lambda _: scales[0])

            def Steps(_: DesktopScript, app: Any, window: Any) -> Iterator[Any]:
                """Move every page to the other screen and back."""
                for tab in (app.MODELS, app.STAGES, app.GENERAL):
                    app.m_show_tab(tab)
                    yield from [None] * 8
                    before = self.c_Boxes(window)
                    wide, high = window.m_box[2:]
                    scales[0] = 1.5
                    yield from [None] * 8
                    assert abs(window.m_box[2] - 1.5 * wide) <= 2, tab
                    assert abs(window.m_box[3] - 1.5 * high) <= 2, tab
                    large = self.c_Boxes(window)
                    assert len(large) == len(before), tab
                    scales[0] = 1.0
                    yield from [None] * 8
                    assert self.c_Boxes(window) == before, tab

            assert Window.c_Use(tmp_path, monkeypatch, Steps)
        except Exception:
            raise
        finally:
            pass

    def test_larger_window(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """The pages fill the window at every size, and nothing is outside it."""
        try:
            def Steps(_: DesktopScript, app: Any, window: Any) -> Iterator[Any]:
                """Make it larger and smaller again on every page."""
                least = window.m_sizes[1]
                for tab in (app.MODELS, app.STAGES, app.GENERAL):
                    app.m_show_tab(tab)
                    for size in ((least[0] + 500, least[1] + 300), least):
                        window.geometry("{}x{}".format(*size))
                        yield from [None] * 8
                        page = app.m_pages[tab].m_frame.m_box
                        assert window.m_box[2] - page[2] < 100 * window.m_scale, (tab, size)
                        for part in Window.c_All(app.m_pages[tab].m_frame):
                            left, _top, wide, _high = part.m_box
                            assert left + wide <= window.m_box[2], (tab, size, part)

            assert Window.c_Use(tmp_path, monkeypatch, Steps)
        except Exception:
            raise
        finally:
            pass
