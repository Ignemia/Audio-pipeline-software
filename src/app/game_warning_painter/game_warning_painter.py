"""Draws the game-start warning in the look of the app's pages (Windows GDI+)."""

import ctypes
import sys

from src.app.enums import GameWarningAction
from src.app.game_warning_button import GameWarningButton
from src.app.game_warning_constants import GameWarningConstants
from src.app.game_warning_theme_constants import GameWarningThemeConstants as Theme


class GameWarningPainter:
    """Colours and measures come from sv-0-tokens.styl; sizes are for 96 dpi."""

    PIXEL_UNIT: int = 2
    PIXEL_FORMAT: int = 0x0026200A  # 32 bit with alpha
    SMOOTH_SHAPES: int = 4
    SMOOTH_TEXT: int = 3

    def __init__(self, scale: float = 1.0) -> None:
        """scale is the monitor's scaling (1.5 at 150 %)."""
        try:
            self.__m_scale: float = scale
            self.__m_token: ctypes.c_void_p = ctypes.c_void_p()
            self.__m_hotkeys: frozenset[GameWarningAction] = frozenset(GameWarningAction)
            self.__m_offered: frozenset[GameWarningAction] = frozenset(GameWarningAction)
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

    def m_set_hotkeys(self, actions: frozenset[GameWarningAction]) -> bool:
        """actions are the buttons whose hotkey works; only they are labelled with it."""
        try:
            self.__m_hotkeys = actions
            return True
        except Exception:
            return False
        finally:
            pass

    def m_set_offered(self, actions: frozenset[GameWarningAction]) -> bool:
        """actions are the buttons this warning shows."""
        try:
            self.__m_offered = actions
            return True
        except Exception:
            return False
        finally:
            pass

    def m_get_boxes(self) -> dict[GameWarningAction, tuple[int, int, int, int]]:
        """Return the place of every button that is shown."""
        try:
            boxes = {
                action: box
                for action, box in Theme.BUTTON_BOXES.items()
                if action in self.__m_offered
            }
            if GameWarningAction.SMALLER_MODEL not in self.__m_offered:
                boxes[GameWarningAction.DISMISS] = Theme.DISMISS_ALONE_BOX
            return boxes
        except Exception:
            return {}
        finally:
            pass

    def m_get_hotkey_label(self, button: GameWarningButton) -> str:
        """Return the hotkey text of a button; empty when its hotkey does not work."""
        try:
            if button.m_action not in self.__m_hotkeys:
                return ""
            return button.m_get_hotkey_label()
        except Exception:
            return ""
        finally:
            pass

    def m_get_size(self) -> tuple[int, int]:
        """Width and height in screen pixels."""
        try:
            return round(Theme.WIDTH * self.__m_scale), round(Theme.HEIGHT * self.__m_scale)
        except Exception:
            return Theme.WIDTH, Theme.HEIGHT
        finally:
            pass

    def m_find_button(self, x: int, y: int) -> GameWarningAction | None:
        """The button at a window position in screen pixels."""
        try:
            for action, (left, top, width, height) in self.m_get_boxes().items():
                inside = 0 <= x / self.__m_scale - left < width
                if inside and 0 <= y / self.__m_scale - top < height:
                    return action
            return None
        except Exception:
            return None
        finally:
            pass

    @staticmethod
    def s_Label(button: GameWarningButton, seconds_left: int) -> str:
        """The dismiss button also counts down."""
        try:
            if button.m_action != GameWarningAction.DISMISS:
                return button.m_label
            return f"{button.m_label}  ({seconds_left}s)"
        except Exception:
            return ""
        finally:
            pass

    def m_paint(
        self, target: int, seconds_left: int, hovered: GameWarningAction | None
    ) -> bool:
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

    def __m_draw(
        self, canvas: ctypes.c_void_p, seconds_left: int, hovered: GameWarningAction | None
    ) -> bool:
        """Header, text and buttons."""
        try:
            self.__m_call("GdipGraphicsClear", canvas, ctypes.c_uint32(Theme.BACKGROUND))
            self.__m_box(canvas, Theme.HEADER, 0, Theme.HEADER_COLOR)
            self.__m_box(canvas, Theme.HEADER_LINE, 0, Theme.BORDER)
            _, _, dot_width, _ = Theme.DOT
            radius = dot_width // 2
            self.__m_box(canvas, Theme.DOT, radius, Theme.WARNING)
            heading = GameWarningConstants.HEADING
            self.__m_text(
                canvas,
                heading,
                Theme.HEADING_BOX,
                Theme.HEADING_SIZE,
                Theme.TEXT_MUTED,
                is_bold=True,
                is_centered=False,
            )
            self.__m_text(
                canvas,
                GameWarningConstants.MESSAGE,
                Theme.MESSAGE_BOX,
                Theme.MESSAGE_SIZE,
                Theme.TEXT,
                is_bold=False,
                is_centered=False,
            )
            boxes = self.m_get_boxes()
            if GameWarningAction.SMALLER_MODEL in boxes:  # the note is about switching
                self.__m_text(
                    canvas,
                    GameWarningConstants.NOTE,
                    Theme.NOTE_BOX,
                    Theme.NOTE_SIZE,
                    Theme.TEXT_MUTED,
                    is_bold=False,
                    is_centered=False,
                )
            for button in GameWarningConstants.BUTTONS:
                if button.m_action not in boxes:
                    continue
                fill, hover, text, dim = Theme.BUTTON_COLORS[button.m_action]
                box = boxes[button.m_action]
                left, top, width, _ = box
                color = hover if button.m_action == hovered else fill
                self.__m_box(canvas, box, Theme.RADIUS, color)
                label = self.s_Label(button, seconds_left)
                row = (left, top + Theme.LABEL_TOP, width, Theme.LABEL_ROW_HEIGHT)
                self.__m_text(
                    canvas, label, row, Theme.LABEL_SIZE, text, is_bold=True, is_centered=True
                )
                row = (left, top + Theme.HOTKEY_TOP, width, Theme.HOTKEY_ROW_HEIGHT)
                self.__m_text(
                    canvas,
                    self.m_get_hotkey_label(button),
                    row,
                    Theme.HOTKEY_SIZE,
                    dim,
                    is_bold=False,
                    is_centered=True,
                )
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
            name = Theme.BOLD_FONT_NAME if is_bold else Theme.FONT_NAME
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
