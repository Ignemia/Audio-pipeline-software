"""Page: the trainings of a sound, the network, the progress."""

from collections.abc import Callable
from functools import partial
from typing import Any

from tools.desktop_ui.desktop_theme import DesktopTheme
from tools.desktop_ui.line_table import LineTable
from tools.desktop_ui.network_drawing import NetworkDrawing
from tools.desktop_ui.progress_drawing import ProgressDrawing
from tools.vad_training.models_page import ModelsPage
from tools.vad_training.torch_module_host import TorchModuleHost
from tools.vad_training.training_program import TrainingProgram
from tools.viewer_trial.sound_card import SoundCard
from tools.viewer_trial.sound_news import SoundNews
from tools.viewer_trial.trial_news import TrialNews


class ModelsTrial:
    """Laid out as ModelsPage: cards above; left the trainings, in the middle the network and the
    progress, right what is known. What is picked is read by another thread.
    """

    LEFT_WIDE: int = 290  # at 100 %
    RIGHT_WIDE: int = 300
    GAP: int = 10
    CARD_GAP: int = 6
    HEAD_HIGH: int = 42
    FACTS_WIDE: int = 272
    LISTED: tuple[tuple[str, int], ...] = (("Training", 0), ("Method", 58), ("Points", 58))
    GENERATIONS: tuple[tuple[str, int], ...] = (
        ("Gen", 0), ("Error", 46), ("Neurons", 54), ("Links", 46), ("", 62))
    HINT: str = "Wheel: zoom. Drag: move. Click: weights. Double click: all."

    def __init__(
        self, parent: int | str, theme: DesktopTheme, on_pick: Callable[[], Any], column: str,
        picked: str,
    ) -> None:
        """Build the page; on_pick is called when something else has to be read."""
        try:
            ui: Any = TorchModuleHost().m_require(DesktopTheme.LIBRARY)
            self.__m_ui: Any = ui
            self.__m_theme: DesktopTheme = theme
            self.__m_on_pick: Callable[[], Any] = on_pick
            self.__m_mark: tuple[Any, ...] | None = None
            self.__m_parent: int | str = parent
            self.m_column: str = column
            self.m_picked: str = picked
            self.__m_sounds: tuple[SoundNews, ...] = ()
            with ui.group(horizontal=True, parent=parent,
                          horizontal_spacing=theme.m_px(self.CARD_GAP)) as cards:
                pass
            self.m_sounds: dict[str, SoundCard] = {
                name: SoundCard(cards, title, partial(self.m_open, name), theme)
                for name, title in zip(
                    TrainingProgram.COLUMNS, TrainingProgram.TITLES, strict=True)}
            ui.add_spacer(parent=parent, height=theme.m_px(2))
            gap = theme.m_px(self.GAP)
            with ui.group(horizontal=True, parent=parent, horizontal_spacing=gap):
                left, middle, right = (
                    theme.m_panel(ui.top_container_stack(), wide) for wide in (
                        theme.m_px(self.LEFT_WIDE), -theme.m_px(self.RIGHT_WIDE) - gap, -1))
            self.__m_middle: int = middle
            self.m_list: LineTable = LineTable(left, self.LISTED, self.m_pick, theme)
            self.__m_build_middle(middle)
            self.m_facts: int = ui.add_text(
                "", parent=right, wrap=theme.m_px(self.FACTS_WIDE))
            self.m_generations: LineTable = LineTable(right, self.GENERATIONS, bool, theme)
            self.m_areas: tuple[int, ...] = (middle, self.__m_place, right)
            self.m_fit()
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize ModelsTrial: {exc}") from exc
        finally:
            pass

    def __m_build_middle(self, middle: int) -> bool:
        """Title, network and progress; the drawings go from edge to edge."""
        try:
            ui, theme = self.__m_ui, self.__m_theme
            ui.bind_item_theme(middle, theme.m_style({"ChildBg": "PANEL"}, {
                "WindowPadding": (1, 1), "ItemSpacing": (0, 0),
                "ChildRounding": (DesktopTheme.ROUND["ChildRounding"],)}))
            head = theme.m_plain(middle, -1, theme.m_px(self.HEAD_HIGH))
            self.m_title: int = ui.add_text("", parent=head, pos=(theme.m_px(15), theme.m_px(11)))
            ui.bind_item_font(self.m_title, theme.m_title)
            self.__m_hint: int = ui.add_text(
                self.HINT, parent=head, color=DesktopTheme.s_Colour("DIM"), pos=(0, 0))
            ui.bind_item_font(self.__m_hint, theme.m_font(11))
            self.__m_place: int = ui.add_child_window(
                parent=middle, width=-1, height=-theme.m_px(ProgressDrawing.HIGH + self.GAP),
                no_scrollbar=True, border=False, no_scroll_with_mouse=True)
            ui.bind_item_theme(self.__m_place, theme.m_style(
                {"ChildBg": "CANVAS"}, {"WindowPadding": (0, 0), "ChildRounding": (0,)}))
            self.m_network: NetworkDrawing = NetworkDrawing(self.__m_place, theme)
            self.m_progress: ProgressDrawing = ProgressDrawing(middle, theme)
            return True
        except Exception:
            raise
        finally:
            pass

    def m_fit(self) -> bool:
        """Give everything that is drawn the room there is; True for a change."""
        try:
            ui, theme = self.__m_ui, self.__m_theme
            whole = int(ui.get_item_rect_size(self.__m_parent)[0])
            middle = int(ui.get_item_rect_size(self.__m_middle)[0])
            if whole <= 0 or middle <= 0:
                return False
            gaps = theme.m_px(self.CARD_GAP) * (len(self.m_sounds) - 1)
            wide = (whole - gaps) // len(self.m_sounds)
            changed = [card.m_fit(wide) for card in self.m_sounds.values()]
            changed += [self.m_progress.m_fit(middle - 2), self.m_network.m_fit()]
            size = ui.get_text_size(self.HINT, font=theme.m_font(11)) or (0.0, 0.0)
            left = middle - theme.m_px(15) - round(size[0])
            ui.configure_item(self.__m_hint, pos=(left, theme.m_px(14)))
            return any(changed)
        except Exception:
            raise
        finally:
            pass

    def __m_mark_sound(self) -> bool:
        """Show the cards; the one of the shown network is lighter."""
        try:
            for place, (name, card) in enumerate(self.m_sounds.items()):
                card.m_show(self.__m_sounds[place] if self.__m_sounds else None,
                            name == self.m_column)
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
            self.__m_sounds = news.m_sounds
            self.__m_mark_sound()
            ui.set_value(self.m_facts, news.m_facts)
            self.m_generations.m_show(list(news.m_generations))
            self.m_progress.m_show(list(news.m_steps))
            if news.m_mark != self.__m_mark:
                self.__m_mark = news.m_mark
                self.m_network.m_show(news.m_view, news.m_message)
            return True
        except Exception:
            raise
        finally:
            pass
