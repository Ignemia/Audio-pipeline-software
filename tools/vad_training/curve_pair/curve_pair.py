"""Two curves over the generations, to compare them."""

import tkinter as tk
from typing import Any

from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.torch_module_host import TorchModuleHost


class CurvePair:
    """Each curve has a name, a colour and values from 0 to 1; the scale fits the best value."""

    SHARP: int = 2
    LEFT: float = 52.0
    RIGHT: float = 14.0
    TOP: float = 26.0
    BOTTOM: float = 20.0
    ROOM: float = 1.1  # above the best value

    def __init__(self, parent: Any, scale: float, height: int, empty: str) -> None:
        """Create the drawing area inside parent; empty is what stands there without values."""
        try:
            host = TorchModuleHost()
            self.__m_draw: Any = host.m_require("PIL.ImageDraw")
            self.__m_image: Any = host.m_require("PIL.Image")
            self.__m_fonts: Any = host.m_require("PIL.ImageFont")
            self.__m_photo: Any = host.m_require("PIL.ImageTk").PhotoImage
            self.__m_scale: float = scale
            self.__m_empty: str = empty
            self.__m_most: float = 1.0
            self.__m_curves: list[tuple[str, str, list[float]]] = []
            self.__m_shown: Any = None
            self.m_widget: tk.Canvas = tk.Canvas(
                parent, bg=T.PANEL, highlightthickness=0, bd=0, height=int(height * scale))
            self.m_widget.bind("<Configure>", lambda _: self.__m_render())
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize CurvePair: {exc}") from exc
        finally:
            pass

    def m_show(self, curves: list[tuple[str, str, list[float]]], most: float) -> bool:
        """Draw (name, colour, values); most are the points that a value of 1 means."""
        try:
            if (curves, most) == (self.__m_curves, self.__m_most):
                return True
            self.__m_curves, self.__m_most = curves, most
            return self.__m_render()
        except Exception:
            return False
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
            except OSError:
                font = self.__m_fonts.load_default(int(10.5 * grow))
            if any(values for _, _, values in self.__m_curves):
                self.__m_paint(brush, font, wide / self.__m_scale, high / self.__m_scale, grow)
            else:
                brush.text((size[0] / 2, size[1] / 2), self.__m_empty, T.DIM, font, "mm")
            small = picture.resize((wide, high), self.__m_image.Resampling.LANCZOS)
            self.__m_shown = self.__m_photo(small)
            self.m_widget.delete("all")
            self.m_widget.create_image(0, 0, image=self.__m_shown, anchor="nw")
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_paint(self, brush: Any, font: Any, wide: float, high: float, grow: float) -> bool:
        """Draw levels, names and curves."""
        try:
            right, bottom = wide - self.RIGHT, high - self.BOTTOM
            top = self.ROOM * max(max(values, default=0.0) for _, _, values in self.__m_curves)
            top, count = max(top, 1e-3), max(len(values) for _, _, values in self.__m_curves)
            for part in (0.0, 0.5, 1.0):
                y = (bottom - (bottom - self.TOP) * part) * grow
                brush.line((self.LEFT * grow, y, right * grow, y), T.BORDER, int(grow))
                brush.text(((self.LEFT - 8.0) * grow, y), f"{part * top * self.__m_most:,.0f}",
                           T.DIM, font, "rm")
            brush.text((right * grow, (bottom + 11.0) * grow), f"generation {count:,}", T.DIM,
                       font, "rm")
            place = self.LEFT
            for name, colour, values in self.__m_curves:
                brush.line((place * grow, 12.0 * grow, (place + 14.0) * grow, 12.0 * grow),
                           colour, int(2.5 * grow))
                brush.text(((place + 20.0) * grow, 12.0 * grow), name, T.TEXT, font, "lm")
                place += 36.0 + brush.textlength(name, font) / grow
                spots = [((self.LEFT + (right - self.LEFT) * step / max(1, count - 1)) * grow,
                          (bottom - (bottom - self.TOP) * value / top) * grow)
                         for step, value in enumerate(values)]
                if len(spots) > 1:
                    brush.line(spots, colour, int(2.0 * grow), "curve")
                elif spots:
                    x, y = spots[0]
                    brush.ellipse((x - 3 * grow, y - 3 * grow, x + 3 * grow, y + 3 * grow), colour)
            return True
        except Exception:
            raise
        finally:
            pass
