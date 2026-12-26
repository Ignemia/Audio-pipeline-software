"""The look of the desktop windows, as a Dear PyGui theme."""

from typing import Any

from tools.vad_training.monitor_theme import MonitorTheme
from tools.vad_training.torch_module_host import TorchModuleHost


class DesktopTheme:
    """The colours of today's windows. Sizes are for 100 % and grow with the screen's scale."""

    LIBRARY: str = "dearpygui.dearpygui"
    PLAIN: str = "C:/Windows/Fonts/segoeui.ttf"
    BOLD: str = "C:/Windows/Fonts/segoeuib.ttf"
    FONT_SIZE: int = 17  # Dear PyGui counts the height of a line, not of a letter
    TITLE_SIZE: int = 20
    COLOURS: dict[str, str] = {  # Dear PyGui's names (mvThemeCol_...) and those of MonitorTheme
        "WindowBg": "APP", "ChildBg": "PANEL", "PopupBg": "RAISED", "Border": "BORDER",
        "FrameBg": "RAISED", "FrameBgHovered": "BORDER", "FrameBgActive": "BORDER",
        "Text": "TEXT", "TextDisabled": "MUTED", "Button": "RAISED", "ButtonHovered": "BORDER",
        "ButtonActive": "ACCENT", "Header": "ACCENT", "HeaderHovered": "BORDER",
        "HeaderActive": "ACCENT", "SliderGrab": "ACCENT", "SliderGrabActive": "ACCENT_LIGHT",
        "Tab": "APP", "TabHovered": "BORDER", "TabActive": "ACCENT", "CheckMark": "SUCCESS",
        "TableHeaderBg": "PANEL", "TableBorderLight": "BORDER", "TableBorderStrong": "BORDER",
        "PlotHistogram": "CYAN", "ScrollbarBg": "PANEL", "ScrollbarGrab": "BORDER",
        "Separator": "BORDER",
    }
    ROUND: dict[str, float] = {
        "FrameRounding": 5.0, "ChildRounding": 8.0, "GrabRounding": 5.0, "TabRounding": 5.0,
        "PopupRounding": 6.0, "ScrollbarRounding": 6.0,
    }
    SPACES: dict[str, tuple[float, float]] = {
        "WindowPadding": (12.0, 10.0), "FramePadding": (8.0, 4.0), "ItemSpacing": (8.0, 6.0),
    }

    def __init__(self) -> None:
        """Nothing is made before there is a window."""
        try:
            self.__m_ui: Any = TorchModuleHost().m_require(self.LIBRARY)
            self.__m_made: list[int | str] = []
            self.m_scale: float = 1.0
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

    def m_bind(self, scale: float) -> bool:
        """Load the fonts for a scale and use the theme everywhere; replaces an earlier one."""
        try:
            ui, self.m_scale = self.__m_ui, scale
            old, self.__m_made = self.__m_made, []
            with ui.font_registry() as fonts:
                plain = ui.add_font(self.PLAIN, self.m_px(self.FONT_SIZE))
                self.m_title = ui.add_font(self.BOLD, self.m_px(self.TITLE_SIZE))
            with ui.theme() as look, ui.theme_component(ui.mvAll):
                for name, colour in self.COLOURS.items():
                    ui.add_theme_color(getattr(ui, f"mvThemeCol_{name}"), self.s_Colour(colour))
                for name, size in self.ROUND.items():
                    ui.add_theme_style(getattr(ui, f"mvStyleVar_{name}"), self.m_px(size))
                for name, (wide, high) in self.SPACES.items():
                    ui.add_theme_style(
                        getattr(ui, f"mvStyleVar_{name}"), self.m_px(wide), self.m_px(high))
            ui.bind_font(plain)
            ui.bind_theme(look)
            self.__m_made = [fonts, look]
            for item in old:
                ui.delete_item(item)
            return True
        except Exception as exc:
            raise RuntimeError(f"the theme cannot be used: {exc}") from exc
        finally:
            pass
