"""A row of buttons of which one is picked."""

from collections.abc import Callable
from typing import Any

from tools.desktop_ui.desktop_theme import DesktopTheme
from tools.vad_training.torch_module_host import TorchModuleHost


class SegmentChoice:
    """Looks like the choices of today's window: one dark bar, the picked name on a light field."""

    EDGE: int = 3  # at 100 %, of the bar around its buttons
    ROOM: int = 7  # left and right of a name

    def __init__(
        self, parent: int | str, names: tuple[str, ...], on_pick: Callable[[str], Any],
        theme: DesktopTheme, size: int = DesktopTheme.USUAL, high: int = 28,
        fill: str = "RAISED",
    ) -> None:
        """Build the bar; size is that of the letters. on_pick is called for another name."""
        try:
            ui: Any = TorchModuleHost().m_require(DesktopTheme.LIBRARY)
            self.__m_ui: Any = ui
            self.__m_on_pick: Callable[[str], Any] = on_pick
            self.m_picked: str = ""
            self.m_buttons: dict[str, int] = {}
            edge, tall = theme.m_px(self.EDGE), theme.m_px(high)
            wides = [round(theme.m_wide(name, size)) + 2 * theme.m_px(self.ROOM) for name in names]
            self.m_frame: int = ui.add_child_window(
                parent=parent, width=sum(wides) + 2 * edge, height=tall, border=False,
                no_scrollbar=True, no_scroll_with_mouse=True)
            ui.bind_item_theme(self.m_frame, theme.m_style(
                {"ChildBg": fill}, {"ChildRounding": (8,), "WindowPadding": (0, 0)}))
            ui.bind_item_font(self.m_frame, theme.m_font(size))
            place = edge
            for name, wide in zip(names, wides, strict=True):
                self.m_buttons[name] = ui.add_button(
                    label=name, parent=self.m_frame, width=wide, height=tall - 2 * edge,
                    pos=(place, edge), user_data=name,
                    callback=lambda _s, _v, name: self.m_pick(name))
                place += wide
            self.__m_on: int | str = theme.m_style(
                {"Button": "ACCENT", "ButtonHovered": "ACCENT_LIGHT"}, {"FramePadding": (0, 0)})
            self.__m_off: int | str = theme.m_style(
                {"Button": "", "ButtonHovered": "BORDER"}, {"FramePadding": (0, 0)})
            self.m_set(names[0])
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize SegmentChoice: {exc}") from exc
        finally:
            pass

    def m_set(self, name: str) -> bool:
        """Show another name as picked; nobody is told."""
        try:
            self.m_picked = name
            for title, button in self.m_buttons.items():
                self.__m_ui.bind_item_theme(button, self.__m_on if title == name else self.__m_off)
            return name in self.m_buttons
        except Exception:
            raise
        finally:
            pass

    def m_pick(self, name: str) -> bool:
        """A button was pressed; the picked one changes nothing."""
        try:
            if name == self.m_picked:
                return False
            self.m_set(name)
            self.__m_on_pick(name)
            return True
        except Exception:
            raise
        finally:
            pass
