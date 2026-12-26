"""The points of a curve as numbers that can be typed."""

from collections.abc import Callable
from typing import Any

from tools.desktop_ui.desktop_theme import DesktopTheme
from tools.vad_training.curve_table import CurveTable
from tools.vad_training.goal_curve import GoalCurve
from tools.vad_training.torch_module_host import TorchModuleHost


class CurveFields:
    """Says the same as CurveTable: left the points before the goal, right those beyond it.

    A value counts after Return or when its field is left.
    """

    FIELD_WIDE: int = 74  # at 100 %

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
            self.__m_wide: int = theme.m_px(self.FIELD_WIDE)
            self.__m_curve: GoalCurve = GoalCurve()
            self.__m_plan: tuple[bool, ...] = ()  # which points lie beyond the goal
            self.m_fields: dict[tuple[int, int], int] = {}
            self.m_buttons: dict[str, int] = {}
            self.m_frame: int = self.__m_ui.add_group(parent=parent, horizontal=True)
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize CurveFields: {exc}") from exc
        finally:
            pass

    def __m_build(self) -> bool:
        """Two fields for every point that can be moved, one for the last point."""
        try:
            ui, points = self.__m_ui, self.__m_curve.m_points
            ui.delete_item(self.m_frame, children_only=True)
            self.m_fields, self.m_buttons = {}, {}
            for side, (title, when, much) in enumerate(CurveTable.HEADS):
                with ui.group(parent=self.m_frame):
                    with ui.group(horizontal=True):
                        ui.add_text(title)
                        self.m_buttons[f"add{side}"] = ui.add_button(
                            label="+", callback=lambda _s, _v, side: self.__m_on_add(
                                self.__m_curve.m_widest(bool(side))), user_data=side)
                    ui.add_text(f"{when}, {much}", color=DesktopTheme.s_Colour("MUTED"))
                    for place, (way, _) in enumerate(points):
                        if self.__m_curve.m_is_fixed(place) or side != int(way > GoalCurve.GOAL[0]):
                            continue
                        with ui.group(horizontal=True):
                            self.__m_line(place, place == len(points) - 1)
                ui.add_spacer(width=self.__m_wide // 2, parent=self.m_frame)
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_line(self, place: int, last: bool) -> bool:
        """Make the fields of one point."""
        try:
            ui = self.__m_ui
            for part in (CurveTable.WHEN, CurveTable.MUCH):
                fixed = last and part == CurveTable.WHEN  # perfect is always 100 %
                field = ui.add_input_text(width=self.__m_wide, decimal=True, enabled=not fixed)
                self.m_fields[place, part] = field
                with ui.item_handler_registry() as events:
                    ui.add_item_deactivated_after_edit_handler(
                        user_data=(place, part, field),
                        callback=lambda _s, _v, key: self.m_set(
                            key[0], key[1], ui.get_value(key[2])))
                ui.bind_item_handler_registry(field, events)
            if self.__m_curve.m_can_go(place):
                self.m_buttons[f"remove{place}"] = ui.add_button(
                    label="\u00d7", user_data=place,
                    callback=lambda _s, _v, place: self.__m_on_remove(place))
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
                self.__m_ui.set_value(field, f"{round(value, 1):g}")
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
