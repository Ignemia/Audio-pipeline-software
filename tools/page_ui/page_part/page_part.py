"""What every part of a page is, apart from its place."""

import time
from collections.abc import Callable
from functools import partial
from typing import Any

from tools.page_ui.page_event import PageEvent
from tools.page_ui.page_fonts import PageFonts
from tools.page_ui.page_surface import PageSurface


class PagePart:
    """Options, events, and calls for later, used like a widget of customtkinter.

    The pages call configure, bind and so on: a name that is not found here is looked for with
    m_ before it. Sizes in options are for 100 % and grow with the window's scale.
    """

    LOOK: dict[str, Any] = {}  # options that are not given
    SIZES: frozenset[str] = frozenset((
        "text", "font", "width", "height", "wraplength", "values", "corner_radius",
        "border_width"))
    HAND: str = "hand2"

    def __init__(self, parent: Any, **options: Any) -> None:
        """Become a part of parent; it is seen when it gets a place."""
        try:
            self.m_parent: Any = parent
            self.m_window: Any = parent.m_window
            self.m_options: dict[str, Any] = {**self.LOOK, **options}
            self.m_children: list[Any] = []
            self.m_columns: dict[int, dict[str, Any]] = {}
            self.m_rows: dict[int, dict[str, Any]] = {}
            self.m_spot: dict[str, Any] = {}  # row, column and so on; stays while it is taken away
            self.m_way: str = ""  # "grid" or "place" while it has a place
            self.m_box: tuple[int, int, int, int] = (0, 0, 1, 1)
            self.m_seen: bool = False
            self.m_over: bool = False  # the mouse is here
            self.m_keeps: bool = False  # the size it asks for does not follow its contents
            self.m_surface: PageSurface | None = None
            self.m_own: PageSurface | None = None
            self.m_node: int | str = 0
            self.m_binds: dict[str, list[Callable[[Any], Any]]] = {}
            self.m_alive: bool = True
            self.m_needed: tuple[int, tuple[float, float]] = (-1, (0.0, 0.0))
            if parent is not self:
                parent.m_children.append(self)
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize PagePart: {exc}") from exc
        finally:
            pass

    def __getattr__(self, name: str) -> Any:
        """Find what customtkinter calls "grid" under "m_grid"."""
        try:
            if name.startswith("m_") or name.startswith("__"):
                raise AttributeError(f"{type(self).__name__} has no {name}")
            return getattr(self, "m_" + name.lstrip("_"))
        except Exception:
            raise
        finally:
            pass

    def m_px(self, size: float) -> int:
        """Return a size at 100 % in pixels."""
        try:
            return round(size * float(self.m_window.m_scale))
        except Exception:
            raise
        finally:
            pass

    def m_get_font(self) -> tuple[str, float]:
        """Return the file and the size in pixels of the font that is set."""
        try:
            font = self.m_options.get("font") or self.m_window.FONT
            return PageFonts.s_File(font), float(font[1]) * float(self.m_window.m_scale)
        except Exception:
            raise
        finally:
            pass

    def m_ground(self) -> Any:
        """Return the colour that is seen behind a see-through part."""
        try:
            colour = self.m_options.get("fg_color", "transparent")
            return self.m_parent.m_ground() if colour in ("", "transparent") else colour
        except Exception:
            raise
        finally:
            pass

    def m_configure(self, **options: Any) -> bool:
        """Change options; only what is really another value is drawn again."""
        try:
            changed = {name: value for name, value in options.items()
                       if name not in self.m_options or self.m_options[name] != value}
            if not changed:
                return False
            self.m_options.update(changed)
            if self.SIZES & changed.keys():
                self.m_window.m_ask_arrange()
            return self.m_redraw()
        except Exception:
            raise
        finally:
            pass

    def m_cget(self, name: str) -> Any:
        """Return an option."""
        try:
            return self.m_options[name]
        except Exception:
            raise
        finally:
            pass

    def m_redraw(self) -> bool:
        """Draw again before the next picture."""
        try:
            self.m_window.m_stale[self] = True
            return True
        except Exception:
            raise
        finally:
            pass

    def m_bind(self, event: str, action: Callable[[Any], Any], add: Any = None) -> bool:
        """Call action with a PageEvent when something happens here."""
        try:
            if add is None and not self.LOOK:
                self.m_binds[event] = []
            self.m_binds.setdefault(event, []).append(action)
            return True
        except Exception:
            raise
        finally:
            pass

    def m_mouse(self, kind: str, event: PageEvent) -> bool:
        """React to the mouse before the pages do; kind is enter, leave, move, press, drag,
        release or wheel. Returns whether it used that.
        """
        try:
            del kind, event
            return False
        except Exception:
            raise
        finally:
            pass

    def m_reach(self, x: int, y: int) -> list[Any]:
        """Return what can be under the mouse at a place, the uppermost first."""
        try:
            return self.m_children[::-1] if x >= 0 and y >= 0 else []
        except Exception:
            raise
        finally:
            pass

    def m_cursor(self) -> str:
        """Return which mouse pointer it wants."""
        try:
            return str(self.m_options.get("cursor", ""))
        except Exception:
            raise
        finally:
            pass

    def m_event_generate(self, event: str) -> bool:
        """Say that something happened, as if the user had done it."""
        try:
            return bool(self.m_window.m_tell(self, event, PageEvent(self)))
        except Exception:
            raise
        finally:
            pass

    def m_after(
        self, wait: float, action: Callable[..., Any] | None = None, *given: Any
    ) -> str:
        """Call something after so many thousandths of a second, or only let them pass."""
        try:
            if action is None:
                time.sleep(wait / 1000.0)
                return ""
            return str(self.m_window.m_later(wait, partial(action, *given)))
        except Exception:
            raise
        finally:
            pass

    def m_after_idle(self, action: Callable[[], Any]) -> str:
        """Call something when all that happened is dealt with."""
        try:
            return str(self.m_window.m_later(-1.0, action))
        except Exception:
            raise
        finally:
            pass

    def m_after_cancel(self, name: str) -> bool:
        """Do not call it any more."""
        try:
            return bool(self.m_window.m_cancel(name))
        except Exception:
            raise
        finally:
            pass

    def m_focus_set(self) -> bool:
        """Take the keyboard: a field in which somebody types is done."""
        try:
            return bool(self.m_window.m_type_in(None))
        except Exception:
            raise
        finally:
            pass

    def m_update(self) -> bool:
        """Deal with all that is waiting."""
        try:
            return bool(self.m_window.m_settle())
        except Exception:
            raise
        finally:
            pass

    m_update_idletasks = m_update

    def m_winfo_children(self) -> list[Any]:
        """Return what is inside."""
        try:
            return list(self.m_children)
        except Exception:
            raise
        finally:
            pass

    def m_winfo_width(self) -> int:
        """Return how wide it is in the window, with all that was asked for until now."""
        try:
            self.m_window.m_arrange()
            return self.m_box[2]
        except Exception:
            raise
        finally:
            pass

    def m_winfo_height(self) -> int:
        """Return how high it is in the window, with all that was asked for until now."""
        try:
            self.m_window.m_arrange()
            return self.m_box[3]
        except Exception:
            raise
        finally:
            pass

    def m_winfo_rootx(self) -> int:
        """Return where it begins, from the left."""
        try:
            return self.m_box[0]
        except Exception:
            raise
        finally:
            pass

    def m_winfo_rooty(self) -> int:
        """Return where it begins, from above."""
        try:
            return self.m_box[1]
        except Exception:
            raise
        finally:
            pass

    def m_winfo_viewable(self) -> bool:
        """Return whether it is in the window now."""
        try:
            return self.m_seen
        except Exception:
            raise
        finally:
            pass

    m_winfo_ismapped = m_winfo_viewable

    def m_winfo_exists(self) -> bool:
        """Return whether it was not destroyed."""
        try:
            return self.m_alive
        except Exception:
            raise
        finally:
            pass
