"""How close the networks came to a perfect one, over all rounds."""

from typing import Any

from tools.desktop_ui.desktop_theme import DesktopTheme
from tools.vad_training.progress_chart import ProgressChart
from tools.vad_training.torch_module_host import TorchModuleHost


class ProgressDrawing:
    """Takes the steps of ProgressChart and puts everything where that one does."""

    HIGH: int = 170  # at 100 %
    LEVELS: tuple[float, ...] = (0.75, 1.0)  # besides the lowest value
    DASH: tuple[int, int] = (7, 4)  # step and length
    WORDS: int = 11

    def __init__(self, parent: int | str, theme: DesktopTheme) -> None:
        """Make the drawing area."""
        try:
            self.__m_ui: Any = TorchModuleHost().m_require(DesktopTheme.LIBRARY)
            self.__m_theme: DesktopTheme = theme
            self.__m_steps: list[dict[str, Any]] = []
            self.__m_wide: int = 0
            self.m_item: int = self.__m_ui.add_drawlist(
                parent=parent, width=100, height=theme.m_px(self.HIGH))
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize ProgressDrawing: {exc}") from exc
        finally:
            pass

    def m_show(self, steps: list[dict[str, Any]]) -> bool:
        """Draw steps with name, colour, minutes, used and values (0 to 1)."""
        try:
            if steps == self.__m_steps:
                return False
            self.__m_steps = steps
            return self.__m_paint()
        except Exception:
            raise
        finally:
            pass

    def m_fit(self, wide: int) -> bool:
        """Take another width."""
        try:
            if wide == self.__m_wide:
                return False
            self.__m_wide = wide
            self.__m_ui.configure_item(self.m_item, width=wide)
            return self.__m_paint()
        except Exception:
            raise
        finally:
            pass

    def __m_text(self, x: float, y: float, text: str, colour: str, right: bool = False) -> bool:
        """Write a text beside a place, left or right of it."""
        try:
            theme = self.__m_theme
            left = x - (theme.m_wide(text, self.WORDS) if right else 0.0)
            high = theme.m_line(self.WORDS)
            self.__m_ui.draw_text((left, y - high / 2), text, size=high, parent=self.m_item,
                                  color=DesktopTheme.s_Colour(colour))
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_paint(self) -> bool:
        """Draw levels, steps and the curve."""
        try:
            ui, theme, steps = self.__m_ui, self.__m_theme, self.__m_steps
            ui.delete_item(self.m_item, children_only=True)
            if not self.__m_wide:
                return False
            left, right = theme.m_px(ProgressChart.LEFT), (
                self.__m_wide - theme.m_px(ProgressChart.RIGHT))
            top, bottom = theme.m_px(ProgressChart.TOP), (
                theme.m_px(self.HIGH) - theme.m_px(ProgressChart.BOTTOM))
            if not steps:
                return self.__m_text(left, (top + bottom) / 2, ProgressChart.EMPTY, "DIM")
            begins, spots, low = ProgressChart.s_Spots(steps, left, right, top, bottom)
            line, grey = {"parent": self.m_item}, DesktopTheme.s_Colour("BORDER")

            def Height(level: float) -> float:
                """Return where a value lies."""
                return bottom - (bottom - top) * (max(low, level) - low) / (1.0 - low)

            for level in (low, *self.LEVELS):
                ui.draw_line((left, Height(level)), (right, Height(level)), color=grey, **line)
                self.__m_text(left - theme.m_px(8), Height(level), f"{level:.0%}", "DIM", True)
            for step, begin, end in zip(steps, begins, [*begins[1:], right], strict=True):
                goal, (apart, long) = float(step.get("goal") or 0.0), self.DASH
                for dash in range(int(begin), int(end) - long, apart) if goal else ():
                    ui.draw_line((dash, Height(goal)), (dash + long, Height(goal)),
                                 color=DesktopTheme.s_Colour("SUCCESS"), **line)
                colour = step["colour"] if step["values"] else "DIM"
                ui.draw_line((begin, theme.m_px(10)), (begin, bottom),
                             color=DesktopTheme.s_Colour(colour), **line)
                if end - begin >= theme.m_px(ProgressChart.LABEL_LEAST):
                    self.__m_text(begin + theme.m_px(5), theme.m_px(15), step["name"], colour)
            blue = DesktopTheme.s_Colour("CYAN")
            if len(spots) > 1:
                ui.draw_polyline(spots, color=blue, thickness=theme.m_px(2), **line)
            elif spots:
                ui.draw_circle(spots[0], theme.m_px(3), color=blue, fill=blue, **line)
            return True
        except Exception:
            raise
        finally:
            pass
