"""The fonts of a window and how wide texts are in them."""

from typing import Any


class PageFonts:
    """Sizes are those of the letters in pixels, as tkinter counts them.

    Dear PyGui counts the height of a whole line. A font is loaded once for every height.
    Widths are measured with the font files, so they are known before there is a window.
    """

    LINE: float = 1.33  # height of a line for letters of size 1
    LINES: tuple[int, ...] = (  # what tkinter leaves for letters of 8, 9, 10 and more pixels
        11, 12, 12, 13, 15, 17, 19, 20, 21, 23, 25, 25, 28, 30, 30, 31, 32, 35, 36, 37, 38, 40,
        41, 42, 45, 45, 46, 47, 48, 50, 51, 52, 54, 55, 57, 59, 60, 61)
    FIRST: int = 8  # letters that this begins with
    WIDER: tuple[str, int, int] = ("segoeui.ttf", 11, 12)  # Windows draws it like the next size
    WIDTHS: str = (  # of its signs from the space on, as hexadecimal numbers
        "33476993335834346666666666338885b777866883465a89"
        "6876587b656343853675764773363977774547595553338")
    FOLDER: str = "C:/Windows/Fonts/"
    PLAIN: str = "segoeui.ttf"
    BOLD: str = "segoeuib.ttf"
    SYMBOLS: str = "seguisym.ttf"
    NAMES: dict[str, str] = {"Segoe UI Symbol": SYMBOLS}
    SIGNS: str = "\u2665\u21b6\u21b7\u2713\u2192"  # not in the usual font

    def __init__(self, library: Any, files: Any) -> None:
        """Take Dear PyGui and PIL's ImageFont."""
        try:
            self.__m_ui: Any = library
            self.__m_files: Any = files
            self.__m_registry: int | str = 0
            self.__m_loaded: dict[tuple[str, float], int | str] = {}
            self.__m_measures: dict[tuple[str, int], Any] = {}
            self.__m_known: dict[tuple[str, str, int], float] = {}
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize PageFonts: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_File(font: Any) -> str:
        """Return the file for a font as customtkinter takes it: (family, size, weight)."""
        try:
            family, _, *weight = font
            if family in PageFonts.NAMES:
                return PageFonts.NAMES[family]
            return PageFonts.BOLD if "bold" in weight else PageFonts.PLAIN
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Line(size: float) -> int:
        """Return how high a line with letters of this size is on a page."""
        try:
            place = round(size) - PageFonts.FIRST
            if 0 <= place < len(PageFonts.LINES):
                return PageFonts.LINES[place]
            return round(size * PageFonts.LINE)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Load(size: float, file: str = PLAIN) -> float:
        """Return the height that Dear PyGui loads letters of this size with."""
        try:
            used = PageFonts.WIDER[2] if (file, round(size)) == PageFonts.WIDER[:2] else size
            return max(1.0, float(round(used * PageFonts.LINE)))
        except Exception:
            raise
        finally:
            pass

    def m_open(self) -> bool:
        """Make room for fonts; those for the scale of another screen stay loaded."""
        try:
            self.__m_registry = self.__m_registry or self.__m_ui.add_font_registry()
            return True
        except Exception:
            raise
        finally:
            pass

    def m_font(self, file: str, line: float) -> int | str:
        """Return the font for lines of this height."""
        try:
            if (file, line) not in self.__m_loaded:
                self.__m_loaded[file, line] = self.__m_ui.add_font(
                    self.FOLDER + file, line, parent=self.__m_registry)
            return self.__m_loaded[file, line]
        except Exception:
            raise
        finally:
            pass

    def m_runs(self, text: str, file: str) -> list[tuple[str, str]]:
        """Cut a text where another file is needed for a sign."""
        try:
            if file == self.SYMBOLS or not any(sign in text for sign in self.SIGNS):
                return [(text, file)]
            runs: list[tuple[str, str]] = []
            for letter in text:
                wanted = self.SYMBOLS if letter in self.SIGNS else file
                if runs and runs[-1][1] == wanted:
                    runs[-1] = (runs[-1][0] + letter, wanted)
                else:
                    runs.append((letter, wanted))
            return runs
        except Exception:
            raise
        finally:
            pass

    def m_wide(self, text: str, file: str, size: float) -> float:
        """Return how wide a line of text is: in whole sizes the same as in tkinter."""
        try:
            whole = max(1, round(size))
            for part, used in (runs := self.m_runs(text, file)):
                if (part, used, whole) not in self.__m_known:
                    self.__m_known[part, used, whole] = self.m_measure(part, used, whole)
            return sum(self.__m_known[part, used, whole] for part, used in runs)
        except Exception:
            raise
        finally:
            pass

    def m_measure(self, text: str, file: str, size: int) -> float:
        """Return how wide a text is that needs one file only."""
        try:
            wide = 0.0
            if (file, size) == self.WIDER[:2]:
                wide = float(sum(int(self.WIDTHS[ord(sign) - ord(" ")], 16)
                                 for sign in text if " " <= sign <= "~"))
                text = "".join(sign for sign in text if not " " <= sign <= "~")
            if (file, size) not in self.__m_measures:
                self.__m_measures[file, size] = self.__m_files.truetype(self.FOLDER + file, size)
            return wide + float(self.__m_measures[file, size].getlength(text))
        except Exception:
            raise
        finally:
            pass

    def m_wrap(self, text: str, file: str, size: float, room: float) -> list[str]:
        """Return the lines of a text; without room it breaks only where it says so.

        As in tkinter a word stays only if the space after it has room too.
        """
        try:
            lines: list[str] = []
            for part in text.split("\n"):
                words = part.split(" ") if room > 0 else [part]
                first = 0
                for place in range(1, len(words)):
                    after = "" if place == len(words) - 1 else " "
                    if self.m_wide(" ".join(words[first:place + 1]) + after, file, size) > room:
                        lines.append(" ".join(words[first:place]))
                        first = place
                lines.append(" ".join(words[first:]))
            return lines
        except Exception:
            raise
        finally:
            pass

    def m_shorten(self, text: str, file: str, size: float, room: float) -> str:
        """Return a text that fits, with dots where it is cut."""
        try:
            if self.m_wide(text, file, size) <= room:
                return text
            for count in range(len(text) - 1, 0, -1):
                short = text[:count] + "\u2026"
                if self.m_wide(short, file, size) <= room:
                    return short
            return ""
        except Exception:
            raise
        finally:
            pass

    def m_cut(self, text: str, file: str, size: float, room: float) -> str:
        """Return the letters that are not all beyond the room."""
        try:
            while len(text) > 1 and self.m_wide(text[:-1], file, size) > room:
                text = text[:-1]
            return text
        except Exception:
            raise
        finally:
            pass
