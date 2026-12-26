"""A picture that remembers how it was drawn, so the graphics card can draw it."""

from typing import Any

import numpy as np


class DrawnPicture:
    """Used by the pages like an image of PIL. Only when somebody asks for its pixels is it
    really painted, by PIL and as it always was.
    """

    LIBRARY: Any = None  # PIL.Image as it is without this class
    PAINTER: Any = None  # PIL.ImageDraw

    def __init__(self, size: tuple[int, int], ground: Any) -> None:
        """Begin with a colour, or with an image of PIL."""
        try:
            self.size: tuple[int, int] = size
            self.m_ground: Any = ground
            self.m_steps: list[tuple[str, str, tuple[Any, ...], dict[str, Any]]] = []
            self.m_shown: tuple[int, int] = size
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize DrawnPicture: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_New(_: str, size: tuple[int, int], colour: Any = 0) -> "DrawnPicture":
        """Do what PIL.Image.new does."""
        try:
            return DrawnPicture(size, colour)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_From(pixels: Any) -> "DrawnPicture":
        """Do what PIL.Image.fromarray does."""
        try:
            image = DrawnPicture.LIBRARY.fromarray(pixels)
            return DrawnPicture(image.size, image)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Same(picture: Any) -> Any:
        """Do what PIL.ImageTk.PhotoImage does: nothing is needed here."""
        try:
            return picture
        except Exception:
            raise
        finally:
            pass

    def m_resize(self, size: tuple[int, int], _: Any = None) -> "DrawnPicture":
        """Return the same drawing for another size."""
        try:
            smaller = DrawnPicture(self.size, self.m_ground)
            smaller.m_steps, smaller.m_shown = self.m_steps, size
            return smaller
        except Exception:
            raise
        finally:
            pass

    resize: Any = m_resize  # the name that PIL has for it

    def m_paint(self) -> Any:
        """Return an image of PIL with all that was drawn."""
        try:
            plain = isinstance(self.m_ground, (str, tuple, int))
            image = self.LIBRARY.new("RGB", self.size, self.m_ground) if plain else (
                self.m_ground.copy())
            for mode, name, given, named in self.m_steps:
                brush = self.PAINTER.Draw(image, mode)
                getattr(brush, name)(*map(self.s_Real, given),
                                     **{key: self.s_Real(value) for key, value in named.items()})
            return image
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Real(value: Any) -> Any:
        """Return the font of PIL in place of the one that only knows its name."""
        try:
            return value.m_real() if hasattr(value, "m_real") else value
        except Exception:
            raise
        finally:
            pass

    def __array__(self, dtype: Any = None, copy: Any = None) -> Any:
        """Return the pixels for numpy."""
        try:
            del copy
            pixels = self.m_paint().__array_interface__
            return self.s_Pixels(pixels, dtype)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Pixels(known: dict[str, Any], dtype: Any) -> Any:
        """Return an array from what PIL tells about an image."""
        try:
            found = np.frombuffer(known["data"], dtype=np.uint8).reshape(known["shape"])
            return found.copy() if dtype is None else found.astype(dtype)
        except Exception:
            raise
        finally:
            pass
