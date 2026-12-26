"""The points of a curve as numbers that can be typed."""

from collections.abc import Callable
from typing import Any

from tools.vad_training.goal_curve import GoalCurve
from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.torch_module_host import TorchModuleHost


class CurveTable:
    """Left the points before the goal, right those beyond it; each says when and how much.

    A value counts after Return or when its field is left. Before the goal "how much" is what a
    value is worth of the goal's points, beyond it what comes on top.
    """

    HEADS: tuple[tuple[str, str, str], ...] = (
        ("Before the goal", "% of the goal", "worth %"),
        ("Beyond the goal", "% of the way to 100 %", "extra %"),
    )
    WHEN: int = 0
    MUCH: int = 1
    WIDE: int = 64
    APART: int = 28  # between the two groups

    def __init__(self, parent: Any, on_change: Callable[[int, float, float], str]) -> None:
        """Build the fields; on_change gets a point and its two values, returns why not or ""."""
        try:
            self.__m_ui: Any = TorchModuleHost().m_require("customtkinter")
            self.__m_on_change: Callable[[int, float, float], str] = on_change
            self.__m_curve: GoalCurve = GoalCurve()
            self.__m_shown: dict[tuple[int, int], str] = {}
            self.m_fields: dict[tuple[int, int], Any] = {}
            self.m_frame: Any = self.__m_ui.CTkFrame(parent, fg_color="transparent")
            self.__m_build()
            self.m_show(self.__m_curve)
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize CurveTable: {exc}") from exc
        finally:
            pass

    def __m_words(self, line: int, column: int, text: str, title: bool = False) -> bool:
        """Put words above the fields."""
        try:
            self.__m_ui.CTkLabel(
                self.m_frame, text=text, font=T.s_Font(12, title), anchor="w", height=20,
                text_color=T.TEXT if title else T.MUTED,
            ).grid(row=line, column=column, columnspan=2 if title else 1, sticky="w", padx=(0, 14))
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_build(self) -> bool:
        """Two fields for every point that can be moved, one for the last point."""
        try:
            lines = [2, 2]
            for side, (title, when, much) in enumerate(self.HEADS):
                self.__m_words(0, 2 * side, title, True)
                self.__m_words(1, 2 * side, when)
                self.__m_words(1, 2 * side + 1, much)
            points = self.__m_curve.m_points
            for place, (way, _) in enumerate(points):
                if self.__m_curve.m_is_fixed(place):
                    continue
                side = int(way > GoalCurve.GOAL[0])
                for part in (self.WHEN, self.MUCH):
                    key = (place, part)
                    entry = self.__m_ui.CTkEntry(
                        self.m_frame, width=self.WIDE, height=28, font=T.s_Font(12),
                        fg_color=T.RAISED, border_color=T.BORDER, justify="center",
                    )
                    entry.grid(row=lines[side], column=2 * side + part, sticky="w", pady=2,
                               padx=(0, self.APART if part == self.MUCH else 0))
                    self.m_fields[key] = entry
                    if part == self.WHEN and place == len(points) - 1:
                        continue  # perfect is always 100 %
                    for event in ("<Return>", "<FocusOut>"):
                        entry.bind(event, lambda _, key=key: self.m_set(
                            *key, self.m_fields[key].get()))
                lines[side] += 1
            return True
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Base(way: float) -> tuple[float, float]:
        """Return what is taken from way and worth of a point before they are shown."""
        try:
            return GoalCurve.GOAL if way > GoalCurve.GOAL[0] else (0.0, 0.0)
        except Exception:
            raise
        finally:
            pass

    def m_show(self, curve: GoalCurve) -> bool:
        """Show a curve; what is typed and not finished stays."""
        try:
            self.__m_curve = curve
            last = len(curve.m_points) - 1
            for (place, part), field in self.m_fields.items():
                way, worth = curve.m_points[place]
                from_way, from_worth = self.s_Base(way)
                value = GoalCurve.FULL * (way - from_way) if part == self.WHEN else (
                    worth - from_worth)
                text = f"{round(value, 1):g}"
                if self.__m_shown.get((place, part)) == text:
                    continue
                self.__m_shown[place, part] = text
                field.configure(state="normal")
                field.delete(0, "end")
                field.insert(0, text)
                if part == self.WHEN and place == last:
                    field.configure(state="disabled", text_color=T.MUTED)
            return True
        except Exception:
            return False
        finally:
            pass

    def m_set(self, place: int, part: int, value: str) -> bool:
        """Take over a typed value; one that cannot be used is put back."""
        try:
            before = self.__m_shown[place, part]
            if value.strip() == before:
                return False
            way, worth = self.__m_curve.m_points[place]
            from_way, from_worth = self.s_Base(way)
            try:
                number = float(value.strip().replace(",", ".").rstrip("% "))
                if part == self.WHEN:
                    way = from_way + number / GoalCurve.FULL
                else:
                    worth = from_worth + number
                problem = self.__m_on_change(place, way, worth)
            except ValueError:
                problem = self.__m_on_change(place, float("nan"), worth)
            if problem:
                field = self.m_fields[place, part]
                field.delete(0, "end")
                field.insert(0, before)
            return not problem
        except Exception:
            return False
        finally:
            pass
