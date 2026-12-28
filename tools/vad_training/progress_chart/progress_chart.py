"""How good a network is, over all rounds of a program."""

import tkinter as tk
from collections.abc import Callable
from typing import Any

from tools.app_log import AppLog
from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.torch_module_host import TorchModuleHost


class ProgressChart:
    """Every step is as wide as it takes minutes, with its method above. Dashed is the target."""

    SHARP: int = 2
    LEFT: float = 46.0
    RIGHT: float = 14.0
    TOP: float = 30.0
    BOTTOM: float = 14.0
    EMPTY: str = "This network has not trained in this program yet"
    LOWEST: float = 0.5
    LABEL_LEAST: float = 58.0  # width of a step from which its name fits

    def __init__(self, parent: Any, scale: float = 1.0) -> None:
        """Create the drawing area inside parent."""
        try:
            host = TorchModuleHost()
            self.__m_draw: Any = host.m_require("PIL.ImageDraw")
            self.__m_image: Any = host.m_require("PIL.Image")
            self.__m_fonts: Any = host.m_require("PIL.ImageFont")
            self.__m_photo: Any = host.m_require("PIL.ImageTk").PhotoImage
            self.__m_scale: float = scale
            self.__m_steps: list[dict[str, Any]] = []
            self.__m_shown: Any = None
            self.m_widget: tk.Canvas = tk.Canvas(
                parent, bg=T.PANEL, highlightthickness=0, bd=0, height=int(170 * scale)
            )
            self.m_on_pick: Callable[[int], Any] = bool
            self.m_widget.bind("<Configure>", lambda _: self.__m_render())
            self.m_widget.bind("<Button-1>", lambda event: self.m_click(float(event.x)))
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize ProgressChart: {exc}") from exc
        finally:
            pass

    def m_show(self, steps: list[dict[str, Any]]) -> bool:
        """Draw steps with name, colour, minutes, used (0 to 1) and values (0 to 1)."""
        try:
            if steps == self.__m_steps:
                return True
            self.__m_steps = steps
            return self.__m_render()
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_click(self, x: float) -> int:
        """Tell the owner which step is at this place (in unscaled pixels); -1 for none."""
        try:
            right = self.m_widget.winfo_width() / self.__m_scale - self.RIGHT
            begins, _, _ = self.s_Spots(self.__m_steps, self.LEFT, right, 0.0, 1.0)
            spot = x / self.__m_scale
            place = max((index for index, begin in enumerate(begins) if begin <= spot), default=-1)
            if place >= 0 and spot <= right:
                self.m_on_pick(place)
                return place
            return -1
        except (ValueError, ZeroDivisionError) as exc:
            return AppLog.s_Expected(exc, -1)
        finally:
            pass

    @staticmethod
    def s_Spots(
        steps: list[dict[str, Any]], left: float, right: float, top: float, bottom: float
    ) -> tuple[list[float], list[tuple[float, float]], float]:
        """Return where each step begins, the points of the curve, and the lowest value shown."""
        try:
            total = sum(step["minutes"] for step in steps) or 1.0
            known = [value for step in steps for value in step["values"]]
            low = min([ProgressChart.LOWEST, *known]) if known else ProgressChart.LOWEST
            begins, spots, before = [], [], 0.0
            for step in steps:
                x = left + (right - left) * before / total
                wide = (right - left) * step["minutes"] / total
                begins.append(x)
                count = len(step["values"])
                for index, value in enumerate(step["values"], 1):
                    high = bottom - (bottom - top) * (value - low) / (1.0 - low)
                    spots.append((x + wide * step["used"] * index / count, high))
                before += step["minutes"]
            return begins, spots, low
        except Exception as exc:
            raise ValueError(f"the progress cannot be drawn: {exc}") from exc
        finally:
            pass

    def __m_render(self) -> bool:
        """Draw everything."""
        try:
            wide, high = self.m_widget.winfo_width(), self.m_widget.winfo_height()
            if wide < 80 or high < 60:
                return False
            grow = self.__m_scale * self.SHARP
            size = (wide * self.SHARP, high * self.SHARP)
            picture = self.__m_image.new("RGB", size, T.PANEL)
            brush = self.__m_draw.Draw(picture)
            try:
                font = self.__m_fonts.truetype("segoeui.ttf", int(10.5 * grow))
            except OSError as exc:
                AppLog.s_Expected(exc, None)
                font = self.__m_fonts.load_default(int(10.5 * grow))
            if self.__m_steps:
                self.__m_paint(brush, font, wide / self.__m_scale, high / self.__m_scale, grow)
            else:
                brush.text((size[0] / 2, size[1] / 2), self.EMPTY, T.DIM, font, "mm")
            small = picture.resize((wide, high), self.__m_image.Resampling.LANCZOS)
            self.__m_shown = self.__m_photo(small)
            self.m_widget.delete("all")
            self.m_widget.create_image(0, 0, image=self.__m_shown, anchor="nw")
            return True
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def __m_paint(self, brush: Any, font: Any, wide: float, high: float, grow: float) -> bool:
        """Draw levels, steps and the curve."""
        try:
            right, bottom = wide - self.RIGHT, high - self.BOTTOM
            begins, spots, low = self.s_Spots(self.__m_steps, self.LEFT, right, self.TOP, bottom)
            for level in (low, 0.75, 1.0):
                y = (bottom - (bottom - self.TOP) * (level - low) / (1.0 - low)) * grow
                brush.line((self.LEFT * grow, y, right * grow, y), T.BORDER, int(grow))
                brush.text(((self.LEFT - 8.0) * grow, y), f"{level:.0%}", T.DIM, font, "rm")
            ends = [*begins[1:], right]
            for step, begin, end in zip(self.__m_steps, begins, ends, strict=True):
                if step.get("goal"):
                    share = (max(low, step["goal"]) - low) / (1.0 - low)
                    y = (bottom - (bottom - self.TOP) * share) * grow
                    for dash in range(int(begin), int(end) - 3, 7):
                        brush.line((dash * grow, y, (dash + 4) * grow, y), T.SUCCESS, int(grow))
                colour = step["colour"] if step["values"] else T.DIM
                brush.line((begin * grow, 10.0 * grow, begin * grow, bottom * grow), colour,
                           int(grow))
                if end - begin >= self.LABEL_LEAST:
                    brush.text(((begin + 5.0) * grow, 15.0 * grow), step["name"], colour, font,
                               "lm")
            if len(spots) > 1:
                brush.line([(x * grow, y * grow) for x, y in spots], T.CYAN, int(2.0 * grow),
                           "curve")
            elif spots:
                x, y = spots[0][0] * grow, spots[0][1] * grow
                brush.ellipse((x - 3 * grow, y - 3 * grow, x + 3 * grow, y + 3 * grow), T.CYAN)
            return True
        except Exception:
            raise
        finally:
            pass
