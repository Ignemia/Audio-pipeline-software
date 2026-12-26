"""Texts are as wide as in tkinter, and break at the same words."""

import sys

import pytest

from tools.page_ui.page_fonts import PageFonts
from tools.vad_training.torch_module_host import TorchModuleHost

pytest.importorskip("PIL")
pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="the fonts of Windows")


class TestPageFonts:
    """The numbers were measured with tkinter 8.6 on Windows 11."""

    PLAIN: str = PageFonts.PLAIN
    LINE: str = "wait for a runner, and more of the graphics card while it is busy"

    @staticmethod
    def c_Fonts() -> PageFonts:
        """Return the fonts without a window."""
        try:
            return PageFonts(None, TorchModuleHost().m_require("PIL.ImageFont"))
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(("text", "file", "size", "wide"), [
        ("General and data", PLAIN, 11, 89), ("General and data", PLAIN, 12, 89),
        ("General and data", PLAIN, 13, 101), ("1,900 / 10,000", PageFonts.BOLD, 11, 71),
        ("1,900 / 10,000", PageFonts.BOLD, 17, 118), ("Speech, stage 1", PageFonts.BOLD, 26, 188),
    ])
    def test_widths(self, text: str, file: str, size: int, wide: int) -> None:
        """Also for the one size that Windows draws like the next."""
        try:
            assert self.c_Fonts().m_wide(text, file, size) == wide
        except Exception:
            raise
        finally:
            pass

    def test_breaks(self) -> None:
        """A word stays in a line only if the space after it has room as well."""
        try:
            fonts = self.c_Fonts()
            whole = self.LINE.removesuffix(" busy")
            room = fonts.m_wide(whole, self.PLAIN, 11)
            assert fonts.m_wrap(self.LINE, self.PLAIN, 11, room)[0] == whole.removesuffix(" is")
            space = fonts.m_wide(" ", self.PLAIN, 11)
            assert fonts.m_wrap(self.LINE, self.PLAIN, 11, room + space) == [whole, "busy"]
            assert fonts.m_wrap(whole, self.PLAIN, 11, room) == [whole], "nothing comes after it"
            assert fonts.m_wrap("a b\nc", self.PLAIN, 11, 0) == ["a b", "c"]
        except Exception:
            raise
        finally:
            pass
