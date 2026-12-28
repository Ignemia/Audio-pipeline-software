"""The error curve of a run: smooth, with hover values; a click picks a generation."""

import tkinter as tk
from collections.abc import Callable
from typing import Any

from tools.app_log import AppLog
from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.torch_module_host import TorchModuleHost


class ScoreChart:
    """Bright: best so far. Faint: each generation's own result. Lower is better."""

    SHARP: int = 2
    LEFT: float = 46.0
    BOTTOM: float = 24.0

    def __init__(self, parent: Any, scale: float = 1.0) -> None:
        """Create the drawing area inside parent."""
        try:
            host = TorchModuleHost()
            self.__m_draw: Any = host.m_require("PIL.ImageDraw")
            self.__m_image: Any = host.m_require("PIL.Image")
            self.__m_fonts: Any = host.m_require("PIL.ImageFont")
            self.__m_photo: Any = host.m_require("PIL.ImageTk").PhotoImage
            self.__m_scale: float = scale
            self.m_widget: tk.Canvas = tk.Canvas(
                parent, bg=T.PANEL, highlightthickness=0, bd=0, height=int(150 * scale)
            )
            self.__m_records: list[dict[str, Any]] = []
            self.__m_hover: int = -1
            self.__m_picked: int = -1
            self.__m_shown: Any = None
            self.m_on_pick: Callable[[int], Any] = bool
            self.m_widget.bind("<Configure>", lambda _: self.__m_render())
            self.m_widget.bind("<Motion>", self.__m_moving)
            self.m_widget.bind("<Leave>", self.__m_left)
            self.m_widget.bind("<Button-1>", self.__m_clicked)
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize ScoreChart: {exc}") from exc
        finally:
            pass

    def m_show(self, records: list[dict[str, Any]], picked: int = -1) -> bool:
        """Draw the history of a run and mark one record."""
        try:
            self.__m_records = [r for r in records if "best_dev_loss" in r]
            self.__m_picked = picked
            return self.__m_render()
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def __m_spots(self, wide: float, high: float) -> tuple[list[Any], list[Any], float, float]:
        """Return the points of both curves and the value range."""
        try:
            best = [float(r["best_dev_loss"]) for r in self.__m_records]
            each = [float(r.get("dev_loss", r["best_dev_loss"])) for r in self.__m_records]
            low = min(best)
            high_value = max(sorted(each)[int(0.97 * (len(each) - 1))], low + 1e-3)
            span = high_value - low
            low, high_value = low - 0.08 * span, high_value + 0.08 * span
            right, bottom = wide - 14.0, high - self.BOTTOM

            def Spot(index: int, value: float) -> tuple[float, float]:
                """Map one record to the drawing."""
                x = self.LEFT + (right - self.LEFT) * index / max(1, len(best) - 1)
                share = (min(value, high_value) - low) / (high_value - low)
                return x, bottom - (bottom - 12.0) * share

            return (
                [Spot(i, v) for i, v in enumerate(best)],
                [Spot(i, v) for i, v in enumerate(each)], low, high_value,
            )
        except Exception:
            raise
        finally:
            pass

    def __m_render(self) -> bool:
        """Draw everything."""
        try:
            wide, high = self.m_widget.winfo_width(), self.m_widget.winfo_height()
            if wide < 60 or high < 40:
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
            if len(self.__m_records) < 2:
                middle = (size[0] / 2, size[1] / 2)
                brush.text(middle, "The curve appears after two results", T.DIM, font, "mm")
            else:
                self.__m_paint(brush, font, wide / self.__m_scale, high / self.__m_scale, grow)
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
        """Draw grid, curves and markers."""
        try:
            best, each, low, top = self.__m_spots(wide, high)
            bottom = high - self.BOTTOM
            self.__m_paint_batches(brush, best, (12.0 * grow, bottom * grow), grow)
            for part in range(4):
                y = (12.0 + (bottom - 12.0) * part / 3) * grow
                value = top - (top - low) * part / 3
                brush.line((self.LEFT * grow, y, (wide - 14.0) * grow, y), T.BORDER, int(grow))
                brush.text(((self.LEFT - 8.0) * grow, y), f"{value:.2f}", T.DIM, font, "rm")
            big = [(x * grow, y * grow) for x, y in best]
            brush.polygon(
                [*big, (big[-1][0], bottom * grow), (big[0][0], bottom * grow)], (56, 189, 248, 26)
            )
            brush.line([(x * grow, y * grow) for x, y in each], (138, 150, 168, 95), int(grow))
            brush.line(big, T.CYAN, int(2.2 * grow), "curve")
            for index, record in enumerate(self.__m_records):
                if record.get("hand_made"):
                    x, y, r = each[index][0] * grow, each[index][1] * grow, 3.5 * grow
                    brush.ellipse((x - r, y - r, x + r, y + r), "#fbbf24")
            count = len(self.__m_records)
            for index in sorted({0, (count - 1) // 2, count - 1}):
                anchor = "la" if index == 0 else "ra" if index == count - 1 else "ma"
                label = self.__m_label(index)
                spot = (best[index][0] * grow, (bottom + 6.0) * grow)
                brush.text(spot, label, T.DIM, font, anchor)
            for index, colour in ((self.__m_picked, T.ACCENT_LIGHT), (self.__m_hover, T.TEXT)):
                if 0 <= index < count:
                    x, y, r = best[index][0] * grow, best[index][1] * grow, 4.0 * grow
                    brush.line((x, 12.0 * grow, x, bottom * grow), colour, int(grow))
                    brush.ellipse((x - r, y - r, x + r, y + r), colour)
            if 0 <= self.__m_hover < count:
                record = self.__m_records[self.__m_hover]
                text = f"{self.__m_label(self.__m_hover)}   best {record['best_dev_loss']:.3f}"
                if "dev_loss" in record:
                    text += f"   this one {record['dev_loss']:.3f}"
                brush.text(((wide - 16.0) * grow, 14.0 * grow), text, T.TEXT, font, "ra")
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_paint_batches(
        self, brush: Any, spots: list[Any], span: tuple[float, float], grow: float
    ) -> bool:
        """Shade every second batch, so the change of training scenes is visible."""
        try:
            start = 0
            for index in range(1, len(self.__m_records) + 1):
                here = self.__m_records[start].get("batch")
                last = index == len(self.__m_records)
                if not last and self.__m_records[index].get("batch") == here:
                    continue
                if here is not None and here % 2:
                    end = spots[min(index, len(spots) - 1)][0]
                    brush.rectangle(
                        (spots[start][0] * grow, span[0], end * grow, span[1]), (119, 137, 242, 20)
                    )
                start = index
            return True
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def __m_label(self, index: int) -> str:
        """Return "Gen 12" or "Step 300"."""
        try:
            record = self.__m_records[index]
            if "step" in record:
                return f"Step {int(record['step']):,}"
            return f"Gen {int(record['generation']):,}"
        except Exception as exc:
            return AppLog.s_Handled(exc, "")
        finally:
            pass

    def __m_index(self, event: Any) -> int:
        """Return the record under the mouse."""
        try:
            wide = self.m_widget.winfo_width() / self.__m_scale
            share = (event.x / self.__m_scale - self.LEFT) / max(1.0, wide - 14.0 - self.LEFT)
            index = round(share * (len(self.__m_records) - 1))
            return index if 0 <= index < len(self.__m_records) else -1
        except Exception as exc:
            return AppLog.s_Handled(exc, -1)
        finally:
            pass

    def __m_moving(self, event: Any) -> bool:
        """Show the values under the mouse."""
        try:
            index = self.__m_index(event)
            if index == self.__m_hover:
                return False
            self.__m_hover = index
            return self.__m_render()
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def __m_left(self, event: Any) -> bool:
        """Hide the hover values."""
        try:
            del event
            self.__m_hover = -1
            return self.__m_render()
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def __m_clicked(self, event: Any) -> bool:
        """Pick the record under the mouse."""
        try:
            index = self.__m_index(event)
            if index < 0:
                return False
            self.m_on_pick(index)
            return True
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass
