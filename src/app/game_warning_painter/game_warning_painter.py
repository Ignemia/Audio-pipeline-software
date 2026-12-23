"""Draws the game-start warning in the look of the app's pages (Windows GDI+)."""

import ctypes
import sys

from src.app.game_warning_constants import GameWarningConstants


class GameWarningPainter:
    """Colours and measures come from ws-1-shell-canvas-nodes.styl; sizes are for 96 dpi."""

    WIDTH: int = 440
    HEIGHT: int = 240
    HEADER: tuple[int, int, int, int] = (0, 0, 440, 36)
    HEADER_LINE: tuple[int, int, int, int] = (0, 35, 440, 1)
    DOT: tuple[int, int, int, int] = (16, 14, 8, 8)
    HEADING: tuple[int, int, int, int] = (32, 8, 392, 20)
    MESSAGE: tuple[int, int, int, int] = (13, 47, 414, 42)
    NOTE: tuple[int, int, int, int] = (13, 93, 414, 20)
    BUTTONS: tuple[tuple[int, int, int, int], ...] = (
        (16, 122, 150, 46),
        (174, 122, 250, 46),
        (16, 176, 408, 46),
    )
    LABEL_TOP: int = 5
    HOTKEY_TOP: int = 25
    RADIUS: int = 6

    BACKGROUND: int = 0xFF161A23
    HEADER_COLOR: int = 0xFF12151D
    BORDER: int = 0xFF262C3B
    WARNING: int = 0xFFFB6340
    TEXT: int = 0xFFE2E8F0
    TEXT_MUTED: int = 0xFF8A96A8
    TEXT_ON_COLOR: int = 0xFFFFFFFF
    # Per button: fill, fill under the mouse, outline, label, hotkey.
    BUTTON_COLORS: tuple[tuple[int, int, int, int, int], ...] = (
        (0xFF1F2533, 0xFF2A3347, 0xFF404B64, TEXT, TEXT_MUTED),
        (0xFF7C4FE0, 0xFF8E64EE, 0xFF9A78F2, TEXT_ON_COLOR, 0xFFE9E1FF),
        (0xFFC42C4D, 0xFFDA3A5D, 0xFFF5365C, TEXT_ON_COLOR, 0xFFFFE3E9),
    )
    FONT_NAME: str = "Segoe UI"
    BOLD_FONT_NAME: str = "Segoe UI Semibold"
    PIXEL_UNIT: int = 2
    PIXEL_FORMAT: int = 0x0026200A  # 32 bit with alpha
    SMOOTH_SHAPES: int = 4
    SMOOTH_TEXT: int = 3

    def __init__(self, scale: float = 1.0, message: str = GameWarningConstants.MESSAGE) -> None:
        """scale is the monitor's scaling (1.5 at 150 %)."""
        try:
            self.__m_scale: float = scale
            self.__m_message: str = message
            self.__m_token: ctypes.c_void_p = ctypes.c_void_p()
            if sys.platform == "win32":
                self.__m_library: ctypes.CDLL = ctypes.WinDLL("gdiplus")
                startup = (ctypes.c_uint64 * 3)(1, 0, 0)
                self.__m_call("GdiplusStartup", ctypes.byref(self.__m_token), startup, None)
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize GameWarningPainter: {exc}") from exc
        finally:
            pass

    def m_close(self) -> bool:
        """Release GDI+."""
        try:
            if not self.__m_token.value:
                return False
            self.__m_library.GdiplusShutdown(self.__m_token)
            self.__m_token = ctypes.c_void_p()
            return True
        except Exception:
            return False
        finally:
            pass

    def m_get_size(self) -> tuple[int, int]:
        """Width and height in screen pixels."""
        try:
            return round(self.WIDTH * self.__m_scale), round(self.HEIGHT * self.__m_scale)
        except Exception:
            return self.WIDTH, self.HEIGHT
        finally:
            pass

    def m_find_button(self, x: int, y: int) -> int | None:
        """The button at a window position in screen pixels."""
        try:
            for index, (left, top, width, height) in enumerate(self.BUTTONS):
                inside = 0 <= x / self.__m_scale - left < width
                if inside and 0 <= y / self.__m_scale - top < height:
                    return index
            return None
        except Exception:
            return None
        finally:
            pass

    @staticmethod
    def s_Label(index: int, seconds_left: int) -> str:
        """The dismiss button also counts down."""
        try:
            label = GameWarningConstants.BUTTONS[index].m_label
            return f"{label}  ({seconds_left}s)" if index == 0 else label
        except Exception:
            return ""
        finally:
            pass

    def m_paint(self, target: int, seconds_left: int, hovered: int | None) -> bool:
        """Draw the whole window on a device context, off screen first so it never flickers."""
        try:
            width, height = self.m_get_size()
            bitmap = self.__m_make(
                "GdipCreateBitmapFromScan0", width, height, 0, self.PIXEL_FORMAT, None
            )
            canvas = self.__m_make("GdipGetImageGraphicsContext", bitmap)
            self.__m_call("GdipSetSmoothingMode", canvas, self.SMOOTH_SHAPES)
            self.__m_call("GdipSetTextRenderingHint", canvas, self.SMOOTH_TEXT)
            self.__m_call(
                "GdipScaleWorldTransform",
                canvas,
                ctypes.c_float(self.__m_scale),
                ctypes.c_float(self.__m_scale),
                0,
            )
            self.__m_draw(canvas, seconds_left, hovered)
            screen = self.__m_make("GdipCreateFromHDC", ctypes.c_void_p(target))
            self.__m_call("GdipDrawImageRectI", screen, bitmap, 0, 0, width, height)
            self.__m_call("GdipDeleteGraphics", screen)
            self.__m_call("GdipDeleteGraphics", canvas)
            self.__m_call("GdipDisposeImage", bitmap)
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_draw(self, canvas: ctypes.c_void_p, seconds_left: int, hovered: int | None) -> bool:
        """Header, text and buttons."""
        try:
            self.__m_call("GdipGraphicsClear", canvas, ctypes.c_uint32(self.BACKGROUND))
            self.__m_box(canvas, self.HEADER, 0, self.HEADER_COLOR)
            self.__m_box(canvas, self.HEADER_LINE, 0, self.BORDER)
            _, _, dot_width, _ = self.DOT
            self.__m_box(canvas, self.DOT, dot_width // 2, self.WARNING)
            self.__m_text(
                canvas, GameWarningConstants.HEADING, self.HEADING, 12, self.TEXT_MUTED, True, False
            )
            self.__m_text(canvas, self.__m_message, self.MESSAGE, 14, self.TEXT, False, False)
            self.__m_text(
                canvas, GameWarningConstants.NOTE, self.NOTE, 12, self.TEXT_MUTED, False, False
            )
            for index, box in enumerate(self.BUTTONS):
                fill, hover, outline, text, dim = self.BUTTON_COLORS[index]
                left, top, width, height = box
                self.__m_box(canvas, box, self.RADIUS, outline)
                inner = (left + 1, top + 1, width - 2, height - 2)
                self.__m_box(canvas, inner, self.RADIUS - 1, hover if index == hovered else fill)
                label = self.s_Label(index, seconds_left)
                row = (left, top + self.LABEL_TOP, width, 20)
                self.__m_text(canvas, label, row, 14, text, True, True)
                row = (left, top + self.HOTKEY_TOP, width, 16)
                hotkey_label = GameWarningConstants.BUTTONS[index].m_hotkey_label
                self.__m_text(canvas, hotkey_label, row, 11, dim, False, True)
            return True
        except Exception as exc:
            raise RuntimeError(f"Warning drawing failed: {exc}") from exc
        finally:
            pass

    def __m_call(self, name: str, *arguments: object) -> bool:
        """Call GDI+ and turn its status code into an error."""
        try:
            status = getattr(self.__m_library, name)(*arguments)
            if status:
                raise RuntimeError(f"status {status}")
            return True
        except Exception as exc:
            raise RuntimeError(f"{name} failed: {exc}") from exc
        finally:
            pass

    def __m_make(self, name: str, *arguments: object) -> ctypes.c_void_p:
        """Call a GDI+ function that returns a new object through its last argument."""
        try:
            made = ctypes.c_void_p()
            self.__m_call(name, *arguments, ctypes.byref(made))
            return made
        except Exception as exc:
            raise RuntimeError(f"{name} failed: {exc}") from exc
        finally:
            pass

    def __m_box(
        self, canvas: ctypes.c_void_p, box: tuple[int, int, int, int], radius: int, color: int
    ) -> bool:
        """Fill a rectangle, with round corners when radius is above 0."""
        try:
            brush = self.__m_make("GdipCreateSolidFill", ctypes.c_uint32(color))
            left, top, width, height = box
            if radius <= 0:
                self.__m_call("GdipFillRectangleI", canvas, brush, left, top, width, height)
            else:
                path = self.__m_make("GdipCreatePath", 0)
                size = 2 * radius
                right, bottom = left + width - size, top + height - size
                corners = (
                    (left, top, 180),
                    (right, top, 270),
                    (right, bottom, 0),
                    (left, bottom, 90),
                )
                for x, y, angle in corners:
                    numbers = (ctypes.c_float(value) for value in (x, y, size, size, angle, 90))
                    self.__m_call("GdipAddPathArc", path, *numbers)
                self.__m_call("GdipClosePathFigure", path)
                self.__m_call("GdipFillPath", canvas, brush, path)
                self.__m_call("GdipDeletePath", path)
            return self.__m_call("GdipDeleteBrush", brush)
        except Exception as exc:
            raise RuntimeError(f"Warning box failed: {exc}") from exc
        finally:
            pass

    def __m_text(
        self,
        canvas: ctypes.c_void_p,
        text: str,
        box: tuple[int, int, int, int],
        size: int,
        color: int,
        is_bold: bool,
        is_centered: bool,
    ) -> bool:
        """Write text into a box, wrapped at its width."""
        try:
            name = self.BOLD_FONT_NAME if is_bold else self.FONT_NAME
            family = self.__m_make("GdipCreateFontFamilyFromName", ctypes.c_wchar_p(name), None)
            font = self.__m_make("GdipCreateFont", family, ctypes.c_float(size), 0, self.PIXEL_UNIT)
            layout = self.__m_make("GdipCreateStringFormat", 0, 0)
            self.__m_call("GdipSetStringFormatAlign", layout, 1 if is_centered else 0)
            brush = self.__m_make("GdipCreateSolidFill", ctypes.c_uint32(color))
            area = (ctypes.c_float * 4)(*box)
            self.__m_call(
                "GdipDrawString", canvas, ctypes.c_wchar_p(text), -1, font, area, layout, brush
            )
            self.__m_call("GdipDeleteBrush", brush)
            self.__m_call("GdipDeleteStringFormat", layout)
            self.__m_call("GdipDeleteFont", font)
            return self.__m_call("GdipDeleteFontFamily", family)
        except Exception as exc:
            raise RuntimeError(f"Warning text failed: {exc}") from exc
        finally:
            pass
