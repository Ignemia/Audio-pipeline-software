"""A slider with a thin line and a round knob, below its title and value."""

from collections.abc import Callable
from typing import Any

from tools.desktop_ui.desktop_theme import DesktopTheme
from tools.vad_training.torch_module_host import TorchModuleHost


class SlimSlider:
    """Dear PyGui's own slider does the work and cannot be seen; the look is drawn over it."""

    HIGH: int = 50  # at 100 %, of the whole
    LINE_AT: int = 36  # the middle of the line
    LINE_HIGH: int = 4
    KNOB: int = 16
    INSIDE: int = 2  # pixels; Dear ImGui keeps this free on both sides
    GAP: int = 8  # between the value and what stands right of it

    def __init__(
        self, parent: int | str, title: str, colour: str, limits: tuple[float, float], wide: int,
        room: int, on_slide: Callable[[float], Any], on_release: Callable[[], Any],
        theme: DesktopTheme,
    ) -> None:
        """Build it; wide and room are at 100 %, room stays free at the right of the title.

        The owner can put something there: a child of m_frame at m_right.
        """
        try:
            ui: Any = TorchModuleHost().m_require(DesktopTheme.LIBRARY)
            self.__m_ui: Any = ui
            self.__m_theme: DesktopTheme = theme
            self.__m_title: str = title
            self.__m_colour: str = colour
            self.__m_limits: tuple[float, float] = limits
            self.__m_wide: int = theme.m_px(wide)
            self.m_right: tuple[int, int] = (self.__m_wide - theme.m_px(room), 0)
            self.m_frame: int = theme.m_plain(parent, self.__m_wide, theme.m_px(self.HIGH))
            self.__m_words: int = ui.add_drawlist(  # beside the room of the owner, not below it
                parent=self.m_frame, width=self.m_right[0], height=theme.m_line() + 2, pos=(0, 0))
            tall = theme.m_line() + 2 * theme.m_px(DesktopTheme.SPACES["FramePadding"][1])
            self.m_item: int = ui.add_slider_float(
                parent=self.m_frame, width=self.__m_wide, format="", no_input=True, clamped=True,
                min_value=limits[0], max_value=limits[1],
                pos=(0, theme.m_px(self.LINE_AT) - tall // 2),
                callback=lambda _sender, value: on_slide(value))
            self.__m_top: int = theme.m_px(self.LINE_AT) - tall // 2
            self.__m_picture: int = ui.add_drawlist(  # after the slider, which so gets the mouse
                parent=self.m_frame, width=self.__m_wide, height=tall, pos=(0, self.__m_top))
            ui.bind_item_theme(self.m_item, theme.m_style(dict.fromkeys(
                ("FrameBg", "FrameBgHovered", "FrameBgActive", "SliderGrab", "SliderGrabActive"),
                ""), {"GrabMinSize": (self.KNOB,)}))
            with ui.item_handler_registry() as events:
                ui.add_item_deactivated_after_edit_handler(callback=lambda: on_release())
            ui.bind_item_handler_registry(self.m_item, events)
            self.m_show(limits[0])
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize SlimSlider: {exc}") from exc
        finally:
            pass

    def m_show(self, value: float, text: str = "", held: bool = False) -> bool:
        """Show a value, and a text for it beside the free room; held: it cannot be moved."""
        try:
            ui, theme, picture = self.__m_ui, self.__m_theme, self.__m_picture
            ui.set_value(self.m_item, value)
            ui.configure_item(self.m_item, enabled=not held)
            for part in (picture, self.__m_words):
                ui.delete_item(part, children_only=True)
            size, knob = theme.m_line(), theme.m_px(self.KNOB)
            ui.draw_text((0, theme.m_px(1)), self.__m_title, size=size,
                         parent=self.__m_words, color=DesktopTheme.s_Colour("TEXT"))
            if text:
                left = self.m_right[0] - theme.m_px(self.GAP) - theme.m_wide(text, bold=True)
                words = ui.draw_text((left, theme.m_px(1)), text, size=size,
                                     parent=self.__m_words, color=DesktopTheme.s_Colour("TEXT"))
                ui.bind_item_font(words, theme.m_font(bold=True))
            least, most = self.__m_limits
            share = min(1.0, max(0.0, (value - least) / (most - least)))
            begin, end = self.INSIDE + knob / 2, self.__m_wide - self.INSIDE - knob / 2
            at, middle = begin + share * (end - begin), theme.m_px(self.LINE_AT) - self.__m_top
            half = theme.m_px(self.LINE_HIGH) / 2
            colour = DesktopTheme.s_Colour("DIM" if held else self.__m_colour)
            for right, tone in ((end, DesktopTheme.s_Colour("BORDER")), (at, colour)):
                ui.draw_rectangle((begin, middle - half), (right, middle + half), color=tone,
                                  fill=tone, rounding=half, parent=picture)
            ui.draw_circle((at, middle), knob / 2, color=colour, fill=colour, parent=picture)
            return not held
        except Exception:
            raise
        finally:
            pass
