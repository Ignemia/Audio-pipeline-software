"""How lists look, used like tkinter's Style."""

from typing import Any


class PageStyle:
    """One table for all windows, by the name of a style."""

    KNOWN: dict[str, dict[str, Any]] = {}

    def __init__(self, window: Any = None) -> None:
        """tkinter wants to know the window; here it does not matter."""
        try:
            self.__m_window: Any = window
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize PageStyle: {exc}") from exc
        finally:
            pass

    def __getattr__(self, name: str) -> Any:
        """Find what tkinter calls "map" under "m_map"."""
        try:
            if name.startswith("m_") or name.startswith("_"):
                raise AttributeError(f"PageStyle has no {name}")
            return getattr(self, "m_" + name)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Get(style: str, name: str, usual: Any) -> Any:
        """Return an option of a style."""
        try:
            return PageStyle.KNOWN.get(style, {}).get(name, usual)
        except Exception:
            raise
        finally:
            pass

    def m_configure(self, style: str, **options: Any) -> bool:
        """Set options."""
        try:
            PageStyle.KNOWN.setdefault(style, {}).update(options)
            return True
        except Exception:
            raise
        finally:
            pass

    def m_map(self, style: str, **options: Any) -> bool:
        """Set the colours of a selected line."""
        try:
            wanted = [dict(options.get(name, ())).get("selected")
                      for name in ("background", "foreground")]
            return all(wanted) and self.m_configure(style, selected=tuple(wanted))
        except Exception:
            raise
        finally:
            pass

    def m_theme_use(self, name: str) -> str:
        """There is only one look."""
        try:
            return name
        except Exception:
            raise
        finally:
            pass

    def m_layout(self, style: str, parts: Any) -> bool:
        """The parts are always the same."""
        try:
            return bool(parts) and style in PageStyle.KNOWN
        except Exception:
            raise
        finally:
            pass
