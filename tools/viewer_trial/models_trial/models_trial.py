"""Page: the trainings of a sound, the network, the progress."""

from collections.abc import Callable
from typing import Any

from tools.desktop_ui.desktop_theme import DesktopTheme
from tools.desktop_ui.line_table import LineTable
from tools.desktop_ui.network_drawing import NetworkDrawing
from tools.vad_training.models_page import ModelsPage
from tools.vad_training.torch_module_host import TorchModuleHost
from tools.vad_training.training_program import TrainingProgram
from tools.viewer_trial.trial_news import TrialNews


class ModelsTrial:
    """Left the list, right the network. What is picked is read by another thread."""

    LIST_WIDE: int = 310  # at 100 %
    HINT: str = (
        "Wheel: zoom. Drag: move. Click: weights. Double click beside it: the whole network.")

    def __init__(
        self, parent: int | str, theme: DesktopTheme, on_pick: Callable[[], Any], column: str,
        picked: str,
    ) -> None:
        """Build the page; on_pick is called when something else has to be read."""
        try:
            ui: Any = TorchModuleHost().m_require(DesktopTheme.LIBRARY)
            self.__m_ui: Any = ui
            self.__m_on_pick: Callable[[], Any] = on_pick
            self.__m_mark: tuple[Any, ...] | None = None
            self.m_column: str = column
            self.m_picked: str = picked
            self.m_sounds: dict[str, int] = {}
            with ui.group(horizontal=True, parent=parent):
                for name, title in zip(
                    TrainingProgram.COLUMNS, TrainingProgram.TITLES, strict=True
                ):
                    self.m_sounds[name] = ui.add_button(
                        label=title, user_data=name,
                        callback=lambda _s, _v, name: self.m_open(name))
            with ui.theme() as self.__m_on, ui.theme_component(ui.mvButton):
                ui.add_theme_color(ui.mvThemeCol_Button, DesktopTheme.s_Colour("ACCENT"))
            with ui.group(horizontal=True, parent=parent):
                with ui.child_window(width=theme.m_px(self.LIST_WIDE), height=-1) as left:
                    pass
                with ui.child_window(width=-1, height=-1, no_scrollbar=True) as right:
                    self.m_title: int = ui.add_text("")
                    self.m_progress: int = ui.add_progress_bar(width=-1, show=False)
                    ui.add_text(self.HINT, color=DesktopTheme.s_Colour("MUTED"))
                    with ui.child_window(width=-1, height=-1, no_scrollbar=True, border=False,
                                         no_scroll_with_mouse=True) as place:
                        pass
                    with ui.theme() as tight, ui.theme_component(ui.mvAll):
                        ui.add_theme_style(ui.mvStyleVar_WindowPadding, 0, 0)
                        ui.add_theme_color(ui.mvThemeCol_ChildBg, DesktopTheme.s_Colour("CANVAS"))
                    ui.bind_item_theme(place, tight)
            self.m_areas: tuple[int, ...] = (right, place)  # nothing here may need scrolling
            self.m_list: LineTable = LineTable(
                left, (("Training", 0), ("Method", 66), ("Points", 62)), self.m_pick, theme)
            self.m_network: NetworkDrawing = NetworkDrawing(place, theme)
            self.__m_mark_sound()
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize ModelsTrial: {exc}") from exc
        finally:
            pass

    def __m_mark_sound(self) -> bool:
        """Colour the button of the shown sound."""
        try:
            for name, button in self.m_sounds.items():
                self.__m_ui.bind_item_theme(button, self.__m_on if name == self.m_column else 0)
            return True
        except Exception:
            raise
        finally:
            pass

    def m_open(self, column: str) -> bool:
        """Show another of the six networks."""
        try:
            if column == self.m_column:
                return False
            self.m_column, self.m_picked = column, ModelsPage.NEWEST
            self.__m_mark_sound()
            self.__m_on_pick()
            return True
        except Exception:
            raise
        finally:
            pass

    def m_pick(self, key: str) -> bool:
        """Show another training."""
        try:
            self.m_picked = key
            self.__m_on_pick()
            return True
        except Exception:
            raise
        finally:
            pass

    def m_refresh(self, news: TrialNews) -> bool:
        """Show what was read; news of what is not picked any more is left out."""
        try:
            fits = news.m_picked in (self.m_picked, ModelsPage.NEWEST)
            if news.m_column != self.m_column or not fits:
                return False
            ui = self.__m_ui
            self.m_list.m_show(list(news.m_lines), news.m_picked)
            ui.set_value(self.m_title, news.m_title or news.m_message)
            ui.configure_item(self.m_progress, show=news.m_progress is not None)
            if news.m_progress is not None:
                done, whole = news.m_progress
                ui.set_value(self.m_progress, done / whole if whole else 0.0)
                ui.configure_item(self.m_progress, overlay=f"{done:,} / {whole:,} networks")
            if news.m_mark != self.__m_mark:
                self.__m_mark = news.m_mark
                self.m_network.m_show(news.m_view, news.m_message)
            return True
        except Exception:
            raise
        finally:
            pass
