"""The look of the desktop windows, as a Dear PyGui theme."""

from typing import Any

from tools.vad_training.monitor_theme import MonitorTheme
from tools.vad_training.torch_module_host import TorchModuleHost


class DesktopTheme:
    """What holds for a whole window. Sizes are for 100 % and grow with the screen's scale."""

    LIBRARY: str = "dearpygui.dearpygui"
    PLAIN: str = "C:/Windows/Fonts/segoeui.ttf"
    LINE: float = 1.33  # Dear PyGui counts the height of a line, tkinter that of a letter
    USUAL: int = 12  # letters at 100 %
    COLOURS: dict[str, str] = {  # Dear PyGui's names (mvThemeCol_...) and those of MonitorTheme
        "WindowBg": "APP", "PopupBg": "RAISED", "Border": "BORDER", "FrameBg": "RAISED",
        "Text": "TEXT", "TextDisabled": "MUTED",
    }

    def __init__(self) -> None:
        """Nothing is made before there is a window."""
        try:
            self.__m_ui: Any = TorchModuleHost().m_require(self.LIBRARY)
            self.__m_look: int | str = 0
            self.__m_fonts: dict[float, int | str] = {}  # by the scale
            self.m_scale: float = 1.0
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
        """Use the colours and the letters for a scale everywhere.

        The font of another scale stays loaded: Dear PyGui 2.3.1 crashes in the next picture
        when a font is deleted that was used in the last one.
        """
        try:
            ui, self.m_scale = self.__m_ui, scale
            if scale not in self.__m_fonts:
                with ui.font_registry():
                    self.__m_fonts[scale] = ui.add_font(
                        self.PLAIN, self.m_px(self.USUAL * self.LINE))
            ui.bind_font(self.__m_fonts[scale])
            if not self.__m_look:
                with ui.theme() as self.__m_look, ui.theme_component(ui.mvAll):
                    for name, colour in self.COLOURS.items():
                        ui.add_theme_color(
                            getattr(ui, f"mvThemeCol_{name}"), self.s_Colour(colour))
                ui.bind_theme(self.__m_look)
            return True
        except Exception as exc:
            raise RuntimeError(f"the theme cannot be used: {exc}") from exc
        finally:
            pass
