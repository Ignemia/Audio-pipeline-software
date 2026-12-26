"""Uses the whole window with the mouse and the keys; test_pages.py runs it on Dear PyGui."""

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from tests.support.desktop_script import DesktopScript
from tests.test_tools.test_specialist_studio import TestSpecialistStudio as Studio
from tools.page_ui.page_menu import PageMenu
from tools.page_ui.page_mouse import PageMouse
from tools.page_ui.page_slider import PageSlider
from tools.page_ui.page_window import PageWindow
from tools.vad_training.specialist_studio import SpecialistStudio


class UseWindow:
    """Made-up trainings; nothing here starts one."""

    @staticmethod
    def c_Middle(part: Any, across: float = 0.5, down: float = 0.5) -> tuple[int, int]:
        """Return a place in a control."""
        try:
            left, top, wide, high = part.m_box
            return round(left + across * wide), round(top + down * high)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_All(part: Any) -> Iterator[Any]:
        """Go through everything that is shown in a part."""
        try:
            for inner in part.m_children:
                if inner.m_seen:
                    yield inner
                    yield from UseWindow.c_All(inner)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Use(folder: Path, monkeypatch: pytest.MonkeyPatch, steps: Any) -> bool:
        """Open the window at its smallest size and let a script use it."""
        try:
            app, scripts = SpecialistStudio(), list[DesktopScript]()
            monkeypatch.setattr(SpecialistStudio, "SIZE", SpecialistStudio.LEAST)
            shown = PageWindow.m_mainloop

            def Loop(window: PageWindow) -> bool:
                """Start the script with the window."""
                scripts.append(DesktopScript(
                    window.m_loop, lambda script: steps(script, app, window)))
                return shown(window)

            monkeypatch.setattr(PageWindow, "m_mainloop", Loop)
            assert app.m_run(str(Studio.c_Runs(folder)), str(folder / "data")) == 0
            return scripts[0].m_check()
        except Exception:
            raise
        finally:
            pass

    def test_hover_and_choose(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """What is under the mouse shows it, and a click does what it says."""
        try:
            def Steps(script: DesktopScript, app: Any, window: Any) -> Iterator[Any]:
                """Hover the network, a button and a card; drag a neuron; change the page."""
                def Hand() -> bool:
                    """Whether the mouse is a hand now."""
                    return bool(window.m_mice.m_answer() == PageMouse.HAND)

                app.m_show_tab(app.MODELS)
                yield from [None] * 6
                page = app.m_pages[app.MODELS]
                network = page._ModelsPage__m_network
                board, places = network.m_widget, network._NetworkCanvas__m_places
                neuron = next(name for name in places if name >= 14)
                spot = (board.m_box[0] + round(places[neuron][0]),
                        board.m_box[1] + round(places[neuron][1]))
                yield from script.m_hover(spot, pictures=4)
                assert network._NetworkCanvas__m_hover == (neuron,) and Hand()
                yield from script.m_mouse(spot, (spot[0] + 40, spot[1] + 15))
                assert network._NetworkCanvas__m_picked == (neuron,)
                assert neuron in network._NetworkCanvas__m_moved
                yield from script.m_hover(self.c_Middle(app.m_go))
                assert app.m_go.m_over and Hand()
                cards = page._ModelsPage__m_cards
                for name, card in cards.items():
                    yield from script.m_hover(self.c_Middle(card.m_frame, 0.3, 0.8))
                    assert Hand(), name
                    yield from script.m_mouse(self.c_Middle(card.m_frame, 0.3, 0.8))
                    assert page._ModelsPage__m_column == name
                yield from script.m_mouse(self.c_Middle(app._SpecialistStudio__m_tabs, 0.4))
                assert app._SpecialistStudio__m_shown == app.STAGES

            assert self.c_Use(tmp_path, monkeypatch, Steps)
        except Exception:
            raise
        finally:
            pass

    def test_change_values(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """Menus, typing, taking back, sliders that share a sum, and the points of a curve."""
        try:
            def Steps(script: DesktopScript, app: Any, window: Any) -> Iterator[Any]:
                """First the settings of a step, then the evaluation."""
                app.m_show_tab(app.STAGES)
                yield from [None] * 6
                page = app.m_pages[app.STAGES]
                yield from script.m_mouse(self.c_Middle(page._StagesPage__m_names))
                assert isinstance(window.m_menu, PageMenu)
                yield from script.m_mouse(
                    (window.m_sizes[1][0] // 2, window.m_sizes[1][1] - 15))
                assert window.m_menu is None, "a click beside the list closes it"
                assert page.m_pick(2, "speech"), "a stage that has not begun"
                yield from [None] * 6
                sheet = next(one for one in page._StagesPage__m_editor.m_sheets
                             if "minutes" in one.m_fields)
                field = sheet.m_fields["minutes"]
                before = field.m_get()
                yield from script.m_type(field.m_item, "45")
                assert field.m_get() == "45" != before
                yield from script.m_mouse(self.c_Middle(app.m_undo.m_buttons[True]))
                assert field.m_get() == before, "taken back with the button"

                app.m_show_tab(app.GENERAL)
                rating = app.m_pages[app.GENERAL].m_rating
                rating.m_pick("Whole network")
                yield from [None] * 6
                sliders = [part for part in self.c_All(app.m_pages[app.GENERAL].m_frame)
                           if isinstance(part, PageSlider)]
                values = [slider.m_value for slider in sliders]
                share = values[0] / sliders[0].m_options["to"]
                yield from script.m_mouse(
                    self.c_Middle(sliders[0], share), self.c_Middle(sliders[0], 0.6))
                after = [slider.m_value for slider in sliders]
                assert after[0] > values[0] and all(
                    new < old for new, old in zip(after[1:], values[1:], strict=True))
                curve = rating.m_curve
                points, box = curve.m_curve, curve.m_canvas.m_box
                x, y = curve.m_place(*points.m_points[2])
                start = (box[0] + round(x), box[1] + round(y))
                yield from script.m_mouse(start, (start[0] - 20, start[1] + 30))
                assert curve.m_curve != points

            assert self.c_Use(tmp_path, monkeypatch, Steps)
        except Exception:
            raise
        finally:
            pass
