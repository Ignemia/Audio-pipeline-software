"""The points of a curve as numbers that can be typed."""

from collections.abc import Callable
from typing import Any

from tools.desktop_ui.desktop_theme import DesktopTheme
from tools.desktop_ui.number_field import NumberField
from tools.vad_training.curve_table import CurveTable
from tools.vad_training.goal_curve import GoalCurve
from tools.vad_training.torch_module_host import TorchModuleHost


class CurveFields:
    """Says the same as CurveTable: left the points before the goal, right those beyond it.

    A value counts after Return or when its field is left.
    """

    FIELD_WIDE: int = 64  # at 100 %
    BUTTON: int = 22
    ROW: int = 25
    STEPS: tuple[tuple[int, int, int], ...] = ((0, 84, 156), (0, 130, 202))  # of the columns

    def __init__(
        self, parent: int | str, on_type: Callable[[int, float, float], str],
        on_add: Callable[[float], Any], on_remove: Callable[[int], Any], theme: DesktopTheme,
    ) -> None:
        """on_type gets a point and its two values, and returns why not, or an empty text."""
        try:
            self.__m_ui: Any = TorchModuleHost().m_require(DesktopTheme.LIBRARY)
            self.__m_on_type: Callable[[int, float, float], str] = on_type
            self.__m_on_add: Callable[[float], Any] = on_add
            self.__m_on_remove: Callable[[int], Any] = on_remove
            self.__m_theme: DesktopTheme = theme
            self.__m_curve: GoalCurve = GoalCurve()
            self.__m_plan: tuple[bool, ...] = ()  # which points lie beyond the goal
            self.m_fields: dict[tuple[int, int], NumberField] = {}
            self.m_buttons: dict[str, int] = {}
            self.m_frame: int = self.__m_ui.add_group(parent=parent, horizontal=True)
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize CurveFields: {exc}") from exc
        finally:
            pass

    def __m_build(self) -> bool:
        """Two fields for every point that can be moved, one for the last point."""
        try:
            ui, theme, points = self.__m_ui, self.__m_theme, self.__m_curve.m_points
            ui.delete_item(self.m_frame, children_only=True)
            self.m_fields, self.m_buttons = {}, {}
            for side, (title, *heads) in enumerate(CurveTable.HEADS):
                steps = self.STEPS[side]
                with ui.group(parent=self.m_frame) as column:
                    line = ui.add_group(horizontal=True, xoffset=theme.m_px(steps[2]))
                    ui.bind_item_font(ui.add_text(title, parent=line), theme.m_font(bold=True))
                    self.m_buttons[f"add{side}"] = theme.m_button(
                        line, "+", lambda side=side: self.__m_on_add(
                            self.__m_curve.m_widest(bool(side))), self.BUTTON, self.BUTTON,
                        colour="TEXT")
                    with ui.group(horizontal=True, xoffset=theme.m_px(steps[1])) as names:
                        for head in heads:
                            ui.add_text(head, color=DesktopTheme.s_Colour("MUTED"))
                    ui.bind_item_font(names, theme.m_font(11))
                    for place, (way, _) in enumerate(points):
                        if not self.__m_curve.m_is_fixed(place) and (
                            side == int(way > GoalCurve.GOAL[0])
                        ):
                            self.__m_line(column, place, place == len(points) - 1, steps)
                ui.add_spacer(width=theme.m_px(self.BUTTON), parent=self.m_frame)
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_line(self, column: int | str, place: int, last: bool, steps: tuple[int, ...]) -> bool:
        """Make the fields of one point."""
        try:
            theme = self.__m_theme
            line = theme.m_plain(
                column, theme.m_px(steps[2] + self.BUTTON), theme.m_px(self.ROW))
            for part in (CurveTable.WHEN, CurveTable.MUCH):
                fixed = last and part == CurveTable.WHEN  # perfect is always 100 %
                self.m_fields[place, part] = NumberField(
                    line, self.FIELD_WIDE,
                    lambda text, part=part: self.m_set(place, part, text), theme,
                    (theme.m_px(steps[int(part == CurveTable.MUCH)]), 0), not fixed)
            if self.__m_curve.m_can_go(place):
                self.m_buttons[f"remove{place}"] = theme.m_button(
                    line, "\u00d7", lambda: self.__m_on_remove(place), self.BUTTON, self.BUTTON,
                    pos=(theme.m_px(steps[2]), 0), colour="SUCCESS")
            return True
        except Exception:
            raise
        finally:
            pass

    def m_show(self, curve: GoalCurve) -> bool:
        """Show a curve; fields are made anew only when points came or went."""
        try:
            self.__m_curve = curve
            plan = tuple(way > GoalCurve.GOAL[0] for way, _ in curve.m_points)
            if plan != self.__m_plan:
                self.__m_plan = plan
                self.__m_build()
            for (place, part), field in self.m_fields.items():
                way, worth = curve.m_points[place]
                from_way, from_worth = CurveTable.s_Base(way)
                value = GoalCurve.FULL * (way - from_way) if part == CurveTable.WHEN else (
                    worth - from_worth)
                field.m_set(f"{round(value, 1):g}")
            return True
        except Exception:
            raise
        finally:
            pass

    def m_set(self, place: int, part: int, text: str) -> bool:
        """Take over a typed value; one that cannot be used is put back."""
        try:
            way, worth = self.__m_curve.m_points[place]
            from_way, from_worth = CurveTable.s_Base(way)
            try:
                number = float(text.strip().replace(",", ".").rstrip("% "))
            except ValueError:
                number = float("nan")
            if part == CurveTable.WHEN:
                way = from_way + number / GoalCurve.FULL
            else:
                worth = from_worth + number
            problem = self.__m_on_type(place, way, worth)
            if problem:
                self.m_show(self.__m_curve)
            return not problem
        except IndexError:
            return False
        finally:
            pass
