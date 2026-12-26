"""One of the six networks at a glance."""

from collections.abc import Callable
from typing import Any

from tools.desktop_ui.desktop_theme import DesktopTheme
from tools.vad_training.torch_module_host import TorchModuleHost
from tools.viewer_trial.sound_news import SoundNews


class SoundCard:
    """Says the same as ModelCard of today's window, without its button: the trial only reads."""

    HIGH: int = 108  # at 100 %
    EDGE: int = 12
    ROUND: int = 10
    POINTS: int = 16  # letters; the longest title still fits beside them
    BAR_HIGH: int = 6
    LINES: tuple[int, ...] = (9, 33, 48, 64, 85)  # top of title, stage, work, goal and count

    def __init__(
        self, parent: int | str, title: str, on_open: Callable[[], Any], theme: DesktopTheme
    ) -> None:
        """Build the card; it takes the width that m_fit gives it."""
        try:
            ui: Any = TorchModuleHost().m_require(DesktopTheme.LIBRARY)
            self.__m_ui: Any = ui
            self.__m_theme: DesktopTheme = theme
            self.__m_title: str = title
            self.__m_shown: tuple[Any, ...] = (None, False)
            self.__m_wide: int = 0
            self.m_item: int = ui.add_drawlist(
                parent=parent, width=100, height=theme.m_px(self.HIGH))
            with ui.handler_registry():
                ui.add_mouse_click_handler(0, callback=lambda: (
                    ui.is_item_hovered(self.m_item) and on_open()))
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize SoundCard: {exc}") from exc
        finally:
            pass

    def m_fit(self, wide: int) -> bool:
        """Take another width."""
        try:
            if wide == self.__m_wide:
                return False
            self.__m_wide = wide
            self.__m_ui.configure_item(self.m_item, width=wide)
            return self.__m_paint()
        except Exception:
            raise
        finally:
            pass

    def m_show(self, news: SoundNews | None, picked: bool) -> bool:
        """Show points, stage, work and goal; the picked card is lighter."""
        try:
            if (news, picked) == self.__m_shown:
                return False
            self.__m_shown = news, picked
            return self.__m_paint()
        except Exception:
            raise
        finally:
            pass

    def __m_text(
        self, line: int, text: str, size: int, colour: str, bold: bool = False, right: bool = False
    ) -> bool:
        """Write one line, from the left or up to the right edge."""
        try:
            ui, theme, edge = self.__m_ui, self.__m_theme, self.__m_theme.m_px(self.EDGE)
            left = self.__m_wide - edge - theme.m_wide(text, size, bold) if right else edge
            words = ui.draw_text((left, theme.m_px(self.LINES[line])), text, parent=self.m_item,
                                 size=theme.m_line(size), color=DesktopTheme.s_Colour(colour))
            ui.bind_item_font(words, theme.m_font(size, bold))
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_paint(self) -> bool:
        """Draw the card."""
        try:
            ui, theme, (news, picked) = self.__m_ui, self.__m_theme, self.__m_shown
            wide, high = self.__m_wide, theme.m_px(self.HIGH)
            if not wide:
                return False
            ui.delete_item(self.m_item, children_only=True)
            ui.draw_rectangle(
                (1, 1), (wide - 1, high - 1), parent=self.m_item, rounding=theme.m_px(self.ROUND),
                color=DesktopTheme.s_Colour("ACCENT" if picked else "BORDER"),
                fill=DesktopTheme.s_Colour("RAISED" if picked else "PANEL"))
            self.__m_text(0, self.__m_title, 13, "TEXT", True)
            if news is None:
                return True
            self.__m_text(0, news.m_points, self.POINTS, "TEXT", True, True)
            self.__m_text(1, news.m_stage, 10, "MUTED", right=True)
            self.__m_text(2, news.m_work, 11, news.m_tone)
            self.__m_text(3, news.m_goal, 11, "MUTED")
            if news.m_count is not None:
                done, whole = news.m_count
                words = f"{done:,} / {whole:,} networks"
                self.__m_text(4, words, 10, "MUTED", right=True)
                edge, tall = theme.m_px(self.EDGE), theme.m_px(self.BAR_HIGH)
                top = theme.m_px(self.LINES[4]) + (theme.m_line(10) - tall) // 2
                end = wide - 2 * edge - theme.m_wide(words, 10)
                share = min(1.0, done / max(1, whole))
                for right, colour in ((end, "BORDER"), (edge + (end - edge) * share, "ACCENT")):
                    if right > edge:
                        tone = DesktopTheme.s_Colour(colour)
                        ui.draw_rectangle((edge, top), (right, top + tall), color=tone, fill=tone,
                                          rounding=tall / 2, parent=self.m_item)
            return True
        except Exception:
            raise
        finally:
            pass
