"""A field for a number, which stands in its middle."""

from collections.abc import Callable
from typing import Any

from tools.desktop_ui.desktop_theme import DesktopTheme
from tools.vad_training.torch_module_host import TorchModuleHost


class NumberField:
    """A value counts after Return or when the field is left."""

    LEAST: int = 4  # pixels at 100 % left of a text

    def __init__(
        self, parent: int | str, wide: int, on_done: Callable[[str], Any], theme: DesktopTheme,
        pos: tuple[int, int] | None = None, enabled: bool = True,
    ) -> None:
        """Build the field; wide is at 100 %, pos in pixels of the window it is in."""
        try:
            ui: Any = TorchModuleHost().m_require(DesktopTheme.LIBRARY)
            self.__m_ui: Any = ui
            self.__m_theme: DesktopTheme = theme
            self.__m_wide: int = theme.m_px(wide)
            place = {} if pos is None else {"pos": pos}
            self.m_item: int = ui.add_input_text(
                parent=parent, width=self.__m_wide, decimal=True, enabled=enabled, **place)
            with ui.theme() as look, ui.theme_component(ui.mvAll, enabled_state=enabled):
                self.__m_room: int = ui.add_theme_style(ui.mvStyleVar_FramePadding, 0, 0)
                if not enabled:
                    ui.add_theme_color(ui.mvThemeCol_Text, DesktopTheme.s_Colour("MUTED"))
            ui.bind_item_theme(self.m_item, look)
            with ui.item_handler_registry() as events:
                ui.add_item_deactivated_after_edit_handler(
                    callback=lambda: on_done(str(ui.get_value(self.m_item))))
            ui.bind_item_handler_registry(self.m_item, events)
            self.m_set("")
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize NumberField: {exc}") from exc
        finally:
            pass

    def m_set(self, text: str) -> bool:
        """Show a text in the middle."""
        try:
            theme = self.__m_theme
            room = max(theme.m_px(self.LEAST), (self.__m_wide - theme.m_wide(text)) / 2.0)
            self.__m_ui.set_value(self.__m_room, (
                room, theme.m_px(DesktopTheme.SPACES["FramePadding"][1])))
            self.__m_ui.set_value(self.m_item, text)
            return bool(text)
        except Exception:
            raise
        finally:
            pass
