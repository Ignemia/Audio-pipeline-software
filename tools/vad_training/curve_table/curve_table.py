"""The points of a curve as numbers that can be typed."""

from collections.abc import Callable
from typing import Any

from tools.app_log import AppLog
from tools.vad_training.goal_curve import GoalCurve
from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.torch_module_host import TorchModuleHost


class CurveTable:
    """Left the points before the goal, right those beyond it; each says when and how much.

    A value counts after Return or when its field is left. "+" adds a point in the middle of the
    longest line of its side, "\u00d7" removes one. Before the goal "how much" is what a
    value is worth of the goal's points, beyond it what comes on top.
    """

    HEADS: tuple[tuple[str, str, str], ...] = (
        ("Before the goal", "% of the goal", "worth %"),
        ("Beyond the goal", "% of the way to 100 %", "extra %"),
    )
    WHEN: int = 0
    MUCH: int = 1
    WIDE: int = 64
    HIGH: int = 24
    APART: int = 28  # between the two groups
    CELLS: int = 3  # when, how much, remove

    def __init__(
        self, parent: Any, on_change: Callable[[int, float, float], str],
        on_add: Callable[[float], Any], on_remove: Callable[[int], Any],
    ) -> None:
        """Build the fields; on_change gets a point and its two values, returns why not or "".

        on_add gets the way of a new point, on_remove the place of an old one.
        """
        try:
            self.__m_ui: Any = TorchModuleHost().m_require("customtkinter")
            self.__m_on_change: Callable[[int, float, float], str] = on_change
            self.__m_on_add: Callable[[float], Any] = on_add
            self.__m_on_remove: Callable[[int], Any] = on_remove
            self.__m_curve: GoalCurve = GoalCurve()
            self.__m_plan: tuple[bool, ...] = ()  # which points lie beyond the goal
            self.__m_shown: dict[tuple[int, int], str] = {}
            self.m_fields: dict[tuple[int, int], Any] = {}
            self.m_frame: Any = self.__m_ui.CTkFrame(parent, fg_color="transparent")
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

    def __m_button(self, line: int, column: int, text: str, command: Callable[[], Any]) -> bool:
        """Put a small button beside the fields."""
        try:
            self.__m_ui.CTkButton(
                self.m_frame, text=text, command=command, width=22, height=22, font=T.s_Font(12),
                fg_color=T.RAISED, hover_color=T.BORDER, text_color=T.TEXT,
            ).grid(row=line, column=column, sticky="w", padx=(0, self.APART))
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_build(self) -> bool:
        """Two fields for every point that can be moved, one for the last point."""
        try:
            for old in self.m_frame.winfo_children():
                old.destroy()
            self.m_fields, self.__m_shown = {}, {}
            lines = [2, 2]
            for side, (title, when, much) in enumerate(self.HEADS):
                first = self.CELLS * side
                self.__m_words(0, first, title, True)
                self.__m_words(1, first, when)
                self.__m_words(1, first + 1, much)
                self.__m_button(0, first + 2, "+", lambda side=side: self.__m_on_add(
                    self.__m_curve.m_widest(bool(side))))
            points = self.__m_curve.m_points
            for place, (way, _) in enumerate(points):
                if self.__m_curve.m_is_fixed(place):
                    continue
                side = int(way > GoalCurve.GOAL[0])
                for part in (self.WHEN, self.MUCH):
                    key = (place, part)
                    entry = self.__m_ui.CTkEntry(
                        self.m_frame, width=self.WIDE, height=self.HIGH, font=T.s_Font(12),
                        fg_color=T.RAISED, border_color=T.BORDER, justify="center",
                    )
                    entry.grid(row=lines[side], column=self.CELLS * side + part, sticky="w",
                               pady=1, padx=(0, 8))
                    self.m_fields[key] = entry
                    if part == self.WHEN and place == len(points) - 1:
                        continue  # perfect is always 100 %
                    for event in ("<Return>", "<FocusOut>"):
                        entry.bind(event, lambda _, key=key: self.m_set(
                            *key, self.m_fields[key].get()))
                if self.__m_curve.m_can_go(place):
                    self.__m_button(lines[side], self.CELLS * side + 2, "\u00d7",
                                    lambda place=place: self.__m_on_remove(place))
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
            plan = tuple(way > GoalCurve.GOAL[0] for way, _ in curve.m_points)
            if plan != self.__m_plan:
                self.__m_plan = plan
                self.__m_build()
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
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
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
            except ValueError as exc:
                AppLog.s_Expected(exc, None)
                problem = self.__m_on_change(place, float("nan"), worth)
            if problem:
                field = self.m_fields[place, part]
                field.delete(0, "end")
                field.insert(0, before)
            return not problem
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass
