"""The name and size of a font for drawings."""

from typing import Any


class DrawnFont:
    """Used by the pages like a font of PIL."""

    LIBRARY: Any = None  # PIL.ImageFont as it is without this class
    USUAL: str = "segoeui.ttf"

    def __init__(self, file: str, size: float) -> None:
        """Remember file and size; nothing is loaded."""
        try:
            self.m_file: str = file
            self.m_size: float = size
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize DrawnFont: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Load(size: float = 10.0) -> "DrawnFont":
        """Do what PIL.ImageFont.load_default does."""
        try:
            return DrawnFont(DrawnFont.USUAL, size)
        except Exception:
            raise
        finally:
            pass

    def m_real(self) -> Any:
        """Return the font of PIL."""
        try:
            return self.LIBRARY.truetype(self.m_file, self.m_size)
        except Exception:
            raise
        finally:
            pass
