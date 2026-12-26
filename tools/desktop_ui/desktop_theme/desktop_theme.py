"""The look of the desktop windows, as a Dear PyGui theme."""

from collections.abc import Callable
from typing import Any

from tools.vad_training.monitor_theme import MonitorTheme
from tools.vad_training.torch_module_host import TorchModuleHost


class DesktopTheme:
    """The colours of today's windows. Sizes are for 100 % and grow with the screen's scale."""

    LIBRARY: str = "dearpygui.dearpygui"
    PLAIN: str = "C:/Windows/Fonts/segoeui.ttf"
    BOLD: str = "C:/Windows/Fonts/segoeuib.ttf"
    SYMBOLS: str = "C:/Windows/Fonts/seguisym.ttf"  # for the arrows of undo and redo
    LINE: float = 1.33  # Dear PyGui counts the height of a line, today's window that of a letter
    USUAL: int = 12  # letters at 100 %, as in today's window
    FONT_SIZE: int = 16  # the same as a line
    TITLE: tuple[int, bool] = (15, True)
    SHARP: int = 200  # letters that widths are measured with
    COLOURS: dict[str, str] = {  # Dear PyGui's names (mvThemeCol_...) and those of MonitorTheme
        "WindowBg": "APP", "ChildBg": "PANEL", "PopupBg": "RAISED", "Border": "BORDER",
        "FrameBg": "RAISED", "FrameBgHovered": "BORDER", "FrameBgActive": "BORDER",
        "Text": "TEXT", "TextDisabled": "MUTED", "Button": "RAISED", "ButtonHovered": "BORDER",
        "ButtonActive": "ACCENT", "Header": "ACCENT", "HeaderHovered": "BORDER",
        "HeaderActive": "ACCENT", "SliderGrab": "ACCENT", "SliderGrabActive": "ACCENT_LIGHT",
        "Tab": "APP", "TabHovered": "BORDER", "TabActive": "ACCENT", "CheckMark": "SUCCESS",
        "TableHeaderBg": "PANEL", "TableBorderLight": "BORDER", "TableBorderStrong": "BORDER",
        "PlotHistogram": "CYAN", "ScrollbarBg": "PANEL", "ScrollbarGrab": "BORDER",
        "Separator": "BORDER", "BorderShadow": "",
    }
    ROUND: dict[str, float] = {
        "FrameRounding": 6.0, "ChildRounding": 12.0, "GrabRounding": 6.0, "TabRounding": 6.0,
        "PopupRounding": 6.0, "ScrollbarRounding": 6.0, "ScrollbarSize": 10.0,
    }
    SPACES: dict[str, tuple[float, float]] = {
        "WindowPadding": (12.0, 10.0), "FramePadding": (8.0, 4.0), "ItemSpacing": (8.0, 6.0),
    }

    def __init__(self) -> None:
        """Nothing is made before there is a window."""
        try:
            self.__m_ui: Any = TorchModuleHost().m_require(self.LIBRARY)
            self.__m_made: list[int | str] = []
            self.__m_fonts: dict[tuple[int, bool], int | str] = {}
            self.__m_styles: dict[str, int | str] = {}
            self.__m_measures: dict[bool, Any] = {}
            self.m_scale: float = 1.0
            self.m_symbols: int | str = 0
            self.m_title: int | str = 0  # font for headings
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize DesktopTheme: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Colour(name: str, alpha: int = 255) -> tuple[int, int, int, int]:
        """Return a colour of MonitorTheme by its name, or one written as "#rrggbb"."""
        try:
            text = name if name.startswith("#") else str(getattr(MonitorTheme, name))
            red, green, blue = bytes.fromhex(text.removeprefix("#"))
            return red, green, blue, alpha
        except (AttributeError, ValueError) as exc:
            raise ValueError(f"there is no colour '{name}'") from exc
        finally:
            pass

    def m_px(self, size: float) -> int:
        """Return a length at 100 % in pixels of this screen."""
        try:
            return round(size * self.m_scale)
        except Exception:
            raise
        finally:
            pass

    def m_font(self, size: int = USUAL, bold: bool = False) -> int | str:
        """Return the font with letters of a size at 100 %; it is loaded once."""
        try:
            if (size, bold) not in self.__m_fonts:
                self.__m_fonts[size, bold] = self.__m_ui.add_font(
                    self.BOLD if bold else self.PLAIN, self.m_line(size), parent=self.__m_made[0])
            return self.__m_fonts[size, bold]
        except Exception:
            raise
        finally:
            pass

    def m_line(self, size: int = USUAL) -> int:
        """Return how high a line with letters of a size is, in pixels of this screen."""
        try:
            return self.m_px(size * self.LINE)
        except Exception:
            raise
        finally:
            pass

    def m_wide(self, text: str, size: int = USUAL, bold: bool = False) -> float:
        """Return how wide a text is, in pixels of this screen; needs no window."""
        try:
            if bold not in self.__m_measures:
                self.__m_measures[bold] = TorchModuleHost().m_require("PIL.ImageFont").truetype(
                    self.BOLD if bold else self.PLAIN, self.SHARP)
            known = float(self.__m_measures[bold].getlength(text))
            return known * self.m_line(size) / self.LINE / self.SHARP
        except Exception:
            raise
        finally:
            pass

    def m_style(
        self, colours: dict[str, str], sizes: dict[str, tuple[float, ...]] | None = None
    ) -> int | str:
        """Return a look for single items: colours by Dear PyGui's names ("" is see-through)."""
        try:
            ui, name = self.__m_ui, repr((colours, sizes))
            if name in self.__m_styles:
                return self.__m_styles[name]
            with ui.theme() as look:
                for used in (True, False):  # also while an item is switched off
                    with ui.theme_component(ui.mvAll, enabled_state=used):
                        for part, colour in colours.items():
                            ui.add_theme_color(
                                getattr(ui, f"mvThemeCol_{part}"),
                                self.s_Colour(colour) if colour else (0, 0, 0, 0))
                        for part, size in (sizes or {}).items():
                            ui.add_theme_style(getattr(ui, f"mvStyleVar_{part}"),
                                               *(self.m_px(side) for side in size))
            self.__m_styles[name] = look
            return look
        except Exception:
            raise
        finally:
            pass

    def m_panel(self, parent: int | str, wide: int, high: int = -1, scrolls: bool = False) -> int:
        """Return a card with frame and room inside; wide and high in pixels, negative: up to."""
        try:
            card = self.__m_ui.add_child_window(
                parent=parent, width=wide, height=high, no_scrollbar=not scrolls)
            self.__m_ui.bind_item_theme(card, self.m_style({"ChildBg": "PANEL"}, {
                "WindowPadding": self.SPACES["WindowPadding"],
                "ChildRounding": (self.ROUND["ChildRounding"],)}))
            return int(card)
        except Exception:
            raise
        finally:
            pass

    def m_plain(self, parent: int | str, wide: int, high: int = -1) -> int:
        """Return a part of a window without frame, background and room inside."""
        try:
            part = self.__m_ui.add_child_window(
                parent=parent, width=wide, height=high, border=False, no_scrollbar=True,
                no_scroll_with_mouse=True)
            self.__m_ui.bind_item_theme(part, self.m_style(
                {"ChildBg": ""}, {"WindowPadding": (0, 0), "ChildRounding": (0,)}))
            return int(part)
        except Exception:
            raise
        finally:
            pass

    def m_button(
        self, parent: int | str, text: str, on_press: Callable[[], Any], wide: int, high: int,
        size: int = 11, pos: tuple[int, int] | None = None, colour: str = "MUTED",
    ) -> int:
        """Return a plain button; wide and high are at 100 %, pos in pixels of its window."""
        try:
            place = {} if pos is None else {"pos": pos}
            button = self.__m_ui.add_button(
                label=text, parent=parent, width=self.m_px(wide), height=self.m_px(high),
                callback=lambda: on_press(), **place)
            self.__m_ui.bind_item_font(button, self.m_font(size))
            self.__m_ui.bind_item_theme(button, self.m_style(
                {"Text": colour}, {"FramePadding": (0, 0)}))
            return int(button)
        except Exception:
            raise
        finally:
            pass

    def m_bind(self, scale: float) -> bool:
        """Load the fonts for a scale and use the theme everywhere; replaces an earlier one."""
        try:
            ui, self.m_scale = self.__m_ui, scale
            old, self.__m_fonts, self.__m_styles = self.__m_made, {}, {}
            with ui.font_registry() as fonts:
                self.m_symbols = ui.add_font(self.SYMBOLS, self.m_line(self.USUAL + 1))
            self.__m_made = [fonts]
            self.m_title = self.m_font(*self.TITLE)
            with ui.theme() as look, ui.theme_component(ui.mvAll):
                for name, colour in self.COLOURS.items():
                    ui.add_theme_color(getattr(ui, f"mvThemeCol_{name}"), (
                        self.s_Colour(colour) if colour else (0, 0, 0, 0)))
                for name, size in self.ROUND.items():
                    ui.add_theme_style(getattr(ui, f"mvStyleVar_{name}"), self.m_px(size))
                for name, (wide, high) in self.SPACES.items():
                    ui.add_theme_style(
                        getattr(ui, f"mvStyleVar_{name}"), self.m_px(wide), self.m_px(high))
            with ui.theme_component(ui.mvInputText, parent=look):
                ui.add_theme_style(ui.mvStyleVar_FrameBorderSize, 1)
            ui.bind_font(self.m_font())
            ui.bind_theme(look)
            self.__m_made.append(look)
            for item in old:
                ui.delete_item(item)
            return True
        except Exception as exc:
            raise RuntimeError(f"the theme cannot be used: {exc}") from exc
        finally:
            pass
