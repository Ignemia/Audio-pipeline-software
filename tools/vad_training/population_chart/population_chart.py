"""Every network of every generation as a dot: left to right in time, the better the lower."""

import tkinter as tk
from collections.abc import Callable
from typing import Any

import numpy as np

from tools.app_log import AppLog
from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.torch_module_host import TorchModuleHost


class PopulationChart:
    """Grey: all networks. Yellow: the user's. Green: liked. A click picks the nearest dot.

    Lines lead from the picked network to its ancestors (blue) and its descendants (orange). Very
    bad networks lie on the upper edge.
    """

    SHARP: int = 2
    LEFT: float = 46.0
    RIGHT: float = 14.0
    TOP: float = 12.0
    BOTTOM: float = 24.0
    REACH: float = 14.0
    SHOWN_SHARE: float = 90.0  # percentile of the errors at the upper edge
    MINE: tuple[int, int, int] = (251, 191, 36)
    LIKED: tuple[int, int, int] = (45, 206, 137)
    PLAIN: tuple[int, int, int] = (138, 150, 168)
    UP: tuple[int, int, int] = (56, 189, 248)
    DOWN: tuple[int, int, int] = (251, 139, 64)

    def __init__(self, parent: Any, scale: float = 1.0, height: int = 260) -> None:
        """Create the drawing area inside parent."""
        try:
            host = TorchModuleHost()
            self.__m_draw: Any = host.m_require("PIL.ImageDraw")
            self.__m_image: Any = host.m_require("PIL.Image")
            self.__m_fonts: Any = host.m_require("PIL.ImageFont")
            self.__m_photo: Any = host.m_require("PIL.ImageTk").PhotoImage
            self.__m_scale: float = scale
            self.m_widget: tk.Canvas = tk.Canvas(
                parent, bg=T.PANEL, highlightthickness=0, bd=0, height=int(height * scale)
            )
            self.__m_rows: dict[str, np.ndarray] = {}
            self.__m_places: tuple[np.ndarray, np.ndarray] = (np.zeros(0), np.zeros(0))
            self.__m_visible: np.ndarray = np.zeros(0, dtype=bool)
            self.__m_picked: int = -1
            self.__m_family: tuple[list[Any], list[Any]] = ([], [])
            self.__m_mine: bool = False
            self.__m_message: str = ""
            self.__m_shown: Any = None
            self.m_on_pick: Callable[[int], Any] = bool
            self.m_widget.bind("<Configure>", lambda _: self.m_draw())
            self.m_widget.bind("<Button-1>", self.__m_clicked)
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize PopulationChart: {exc}") from exc
        finally:
            pass

    def m_show(
        self, rows: dict[str, np.ndarray], picked: int = -1,
        family: tuple[list[Any], list[Any]] = ([], []), only_mine: bool = False,
        message: str = "",
    ) -> bool:
        """Draw the rows of a PopulationHistory; the message stands in for missing ones."""
        try:
            self.__m_rows, self.__m_picked, self.__m_family = rows, picked, family
            self.__m_mine, self.__m_message = only_mine, message
            return self.m_draw()
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_draw(self) -> bool:
        """Draw everything in the present size."""
        try:
            wide, high = self.m_widget.winfo_width(), self.m_widget.winfo_height()
            if wide < 60 or high < 60:
                return False
            grow = self.__m_scale * self.SHARP
            size = (wide * self.SHARP, high * self.SHARP)
            picture = self.__m_image.new("RGB", size, T.PANEL)
            brush = self.__m_draw.Draw(picture, "RGBA")
            try:
                font = self.__m_fonts.truetype("segoeui.ttf", int(10.5 * grow))
            except OSError as exc:
                AppLog.s_Expected(exc, None)
                font = self.__m_fonts.load_default(int(10.5 * grow))
            if self.__m_rows and self.__m_rows["key"].size:
                self.__m_paint_axes(brush, font, wide / self.__m_scale, high / self.__m_scale)
                picture = self.__m_paint_dots(picture, grow)
                brush = self.__m_draw.Draw(picture, "RGBA")
                self.__m_paint_family(brush, grow)
            else:
                middle = (size[0] / 2, size[1] / 2)
                brush.text(middle, self.__m_message, T.DIM, font, "mm", align="center")
            small = picture.resize((wide, high), self.__m_image.Resampling.LANCZOS)
            self.__m_shown = self.__m_photo(small)
            self.m_widget.delete("all")
            self.m_widget.create_image(0, 0, image=self.__m_shown, anchor="nw")
            return True
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def __m_paint_axes(self, brush: Any, font: Any, wide: float, high: float) -> bool:
        """Work out where every dot goes; draw the grid with its numbers."""
        try:
            times, errors = self.__m_rows["generation"], self.__m_rows["error"]
            grow = self.__m_scale * self.SHARP
            low = float(errors.min())
            top = max(float(np.percentile(errors, self.SHOWN_SHARE)), low + 1e-3)
            low, top = low - 0.05 * (top - low), top + 0.05 * (top - low)
            right, bottom = wide - self.RIGHT, high - self.BOTTOM
            first, last = int(times.min()), int(times.max())
            step = (right - self.LEFT) / max(1, last - first + 1)
            spread = (self.__m_rows["key"] * 0.618034) % 1.0  # dots of a generation side by side
            x = self.LEFT + step * (times - first + 0.12 + 0.76 * spread)
            share = (np.minimum(errors, top) - low) / (top - low)
            self.__m_places = (x, bottom - (bottom - self.TOP) * share)
            mine = self.__m_rows["mark"].astype(np.int64) > 0
            self.__m_visible = mine if self.__m_mine else np.ones(times.size, dtype=bool)
            for part in range(4):
                y = (self.TOP + (bottom - self.TOP) * part / 3) * grow
                brush.line((self.LEFT * grow, y, right * grow, y), T.BORDER, int(grow))
                value = top - (top - low) * part / 3
                brush.text(((self.LEFT - 8.0) * grow, y), f"{value:.2f}", T.DIM, font, "rm")
            parts = max(1, min(last - first, 6))
            shown = {first + (last - first) * part // parts for part in range(parts + 1)}
            for time in sorted(shown):
                spot = ((self.LEFT + step * (time - first + 0.5)) * grow, (bottom + 6.0) * grow)
                brush.text(spot, f"Gen {time:,}", T.DIM, font, "ma")
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_paint_dots(self, picture: Any, grow: float) -> Any:
        """Draw all dots at once: a run has far more than single shapes could be drawn for."""
        try:
            canvas = np.asarray(picture, dtype=np.float32).copy()
            marks = self.__m_rows["mark"].astype(np.int64)
            calm, count = 0.6 if any(self.__m_family) else 1.0, float(self.__m_visible.sum())
            crowd, large = 12_000.0 / max(12_000.0, count), 1.0 + 1.2 * min(1.0, 1_500.0 / count)
            for chosen, colour, size, strength in (
                (marks == 0, self.PLAIN, 1.6 * large, 0.25 + 0.55 * crowd),
                ((marks & 2) == 0, self.MINE, 2.2 * large, 0.9),
                ((marks & 2) > 0, self.LIKED, 2.2 * large, 0.9),
            ):
                use = self.__m_visible & chosen & ((marks > 0) | (colour == self.PLAIN))
                x, y = (np.rint(place[use] * grow).astype(np.int64) for place in self.__m_places)
                cover = np.zeros(canvas.shape[:2], dtype=np.float32)
                radius = round(size * grow / 2.0)
                for down in range(-radius, radius + 1):
                    for over in range(-radius, radius + 1):
                        if down * down + over * over <= radius * radius + 1:
                            rows = np.clip(y + down, 0, canvas.shape[0] - 1)
                            columns = np.clip(x + over, 0, canvas.shape[1] - 1)
                            np.maximum.at(cover, (rows, columns), strength * calm)
                canvas += cover[..., None] * (np.array(colour, dtype=np.float32) - canvas)
            return self.__m_image.fromarray(canvas.astype(np.uint8))
        except Exception:
            raise
        finally:
            pass

    def __m_paint_family(self, brush: Any, grow: float) -> bool:
        """Draw the lines of the picked network, then itself."""
        try:
            if not 0 <= self.__m_picked < self.__m_places[0].size:
                return False
            x, y = (place * grow for place in self.__m_places)
            for lines, colour in zip(self.__m_family, (self.UP, self.DOWN), strict=True):
                alpha = max(40, 170 - len(lines) // 3)
                for older, younger in lines:
                    ends = (x[older], y[older], x[younger], y[younger])
                    brush.line(ends, (*colour, alpha), max(1, int(grow)))
                r = 2.2 * grow
                for row in {row for line in lines for row in line}:
                    brush.ellipse((x[row] - r, y[row] - r, x[row] + r, y[row] + r), colour)
            here, there, r = x[self.__m_picked], y[self.__m_picked], 5.0 * grow
            brush.ellipse((here - r, there - r, here + r, there + r), T.ACCENT_LIGHT, T.TEXT,
                          max(1, int(1.4 * grow)))
            return True
        except Exception:
            raise
        finally:
            pass

    def m_nearest(self, x: float, y: float) -> int:
        """Return the row of the dot at this place (in unscaled pixels), -1 when none is near."""
        try:
            left, top = self.__m_places
            away = (left - x) ** 2 + (top - y) ** 2
            away = np.where(self.__m_visible, away, np.inf)
            nearest = int(np.argmin(away))
            return nearest if away[nearest] <= self.REACH**2 else -1
        except ValueError as exc:
            return AppLog.s_Expected(exc, -1)
        finally:
            pass

    def __m_clicked(self, event: Any) -> bool:
        """Pick the dot under the mouse."""
        try:
            row = self.m_nearest(event.x / self.__m_scale, event.y / self.__m_scale)
            return row >= 0 and bool(self.m_on_pick(row))
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass
