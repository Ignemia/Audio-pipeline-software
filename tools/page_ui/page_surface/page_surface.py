"""A part of the window that cuts off what is drawn beyond its edges."""

from typing import Any


class PageSurface:
    """One Dear PyGui drawing; the parts of the pages get a node in it each.

    A drawing cannot be put at a place of a window, but a window inside it can.
    """

    def __init__(self, library: Any, home: int | str) -> None:
        """home is the Dear PyGui window that the drawing is made in."""
        try:
            self.__m_ui: Any = library
            self.__m_box: tuple[int, int, int, int] = (0, 0, 0, 0)
            self.__m_shown: bool = True
            self.__m_home: int | str = library.add_child_window(
                parent=home, width=1, height=1, border=False, no_scrollbar=True,
                no_scroll_with_mouse=True)
            self.m_item: int | str = library.add_drawlist(parent=self.__m_home, width=1, height=1)
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize PageSurface: {exc}") from exc
        finally:
            pass

    def m_fit(self, box: tuple[int, int, int, int]) -> bool:
        """Put the drawing at a place of the window; returns whether it was elsewhere."""
        try:
            if box == self.__m_box:
                return False
            moved = box[:2] != self.__m_box[:2]
            self.__m_box = box
            size = {"width": max(1, box[2]), "height": max(1, box[3])}
            self.__m_ui.configure_item(self.__m_home, pos=box[:2], **size)
            self.__m_ui.configure_item(self.m_item, **size)
            return moved
        except Exception:
            raise
        finally:
            pass

    def m_show(self, shown: bool) -> bool:
        """Show or hide all of it."""
        try:
            if shown != self.__m_shown:
                self.__m_shown = shown
                self.__m_ui.configure_item(self.__m_home, show=shown)
            return shown
        except Exception:
            raise
        finally:
            pass

    def m_corner(self) -> tuple[int, int]:
        """Return its place in the window."""
        try:
            return self.__m_box[:2]
        except Exception:
            raise
        finally:
            pass

    def m_box(self) -> tuple[int, int, int, int]:
        """Return its place and size."""
        try:
            return self.__m_box
        except Exception:
            raise
        finally:
            pass

    def m_node(self) -> int | str:
        """Return a new place to draw in; later ones lie above earlier ones."""
        try:
            return self.__m_ui.add_draw_node(parent=self.m_item)
        except Exception:
            raise
        finally:
            pass

    def m_remove(self) -> bool:
        """Take the drawing out of the window."""
        try:
            self.__m_ui.delete_item(self.__m_home)
            return True
        except Exception:
            raise
        finally:
            pass
