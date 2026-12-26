"""Writes down what the pages draw."""

from collections.abc import Callable
from typing import Any

from tools.page_ui.drawn_picture import DrawnPicture


class DrawnBrush:
    """Used by the pages like PIL.ImageDraw.Draw: line, text, ellipse and all others."""

    def __init__(self, picture: DrawnPicture, mode: str = "RGB") -> None:
        """Draw into a picture."""
        try:
            self.__m_picture: DrawnPicture = picture
            self.__m_mode: str = mode
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize DrawnBrush: {exc}") from exc
        finally:
            pass

    def __getattr__(self, name: str) -> Callable[..., Any]:
        """Return a call that is kept with all it was given."""
        try:
            if name.startswith("_") or name.startswith("m_"):
                raise AttributeError(f"DrawnBrush has no {name}")
            if name == "textlength":
                return self.m_text_length

            def Keep(*given: Any, **named: Any) -> None:
                """Add a step to the picture."""
                self.__m_picture.m_steps.append((self.__m_mode, name, given, named))

            return Keep
        except Exception:
            raise
        finally:
            pass

    def m_text_length(self, text: str, font: Any = None) -> float:
        """Return how wide a text is."""
        try:
            return float(font.m_real().getlength(text))
        except Exception:
            raise
        finally:
            pass
