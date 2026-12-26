"""A curve whose points can be dragged, added, removed and typed."""

from collections.abc import Callable
from typing import Any

from tools.desktop_ui.curve_fields import CurveFields
from tools.desktop_ui.desktop_theme import DesktopTheme
from tools.vad_training.curve_editor import CurveEditor
from tools.vad_training.goal_curve import GoalCurve
from tools.vad_training.torch_module_host import TorchModuleHost


class CurvePlot:
    """GoalCurve decides what is allowed, as in CurveEditor of today's window.

    The change is reported when a point is let go. The start and the goal stay where they are.
    """

    LEFT: int = 0  # mouse buttons
    RIGHT: int = 1
    PLOT_HIGH: int = 296  # at 100 %, with FEW lines of fields below it
    FEW: int = 4
    DASHES: int = 30  # of the line at the goal
    DOTS: tuple[int, int] = (8, 4)  # at 100 %, of points that move and that do not
    WIDE: int = 560
    SPACE: int = 6  # between two lines

    def __init__(
        self, parent: int | str, on_change: Callable[[GoalCurve], str], theme: DesktopTheme
    ) -> None:
        """Build plot, words and fields; on_change returns why it is refused, or ""."""
        try:
            ui: Any = TorchModuleHost().m_require(DesktopTheme.LIBRARY)
            self.__m_ui: Any = ui
            self.__m_theme: DesktopTheme = theme
            self.__m_on_change: Callable[[GoalCurve], str] = on_change
            self.__m_before: GoalCurve | None = None  # when a point was taken
            self.m_curve: GoalCurve = GoalCurve()
            self.m_points: dict[int, int] = {}  # place in the curve and its control
            self.m_plot: int = ui.add_plot(
                parent=parent, width=-1, height=theme.m_px(self.PLOT_HIGH), no_menus=True,
                no_box_select=True, no_mouse_pos=True)
            ways = ui.add_plot_axis(
                ui.mvXAxis, parent=self.m_plot, no_highlight=True, no_gridlines=True,
                no_tick_marks=True)
            self.__m_axis: int = ui.add_plot_axis(
                ui.mvYAxis, parent=self.m_plot, no_highlight=True, no_tick_marks=True)
            ui.set_axis_limits(ways, -0.04, GoalCurve.PERFECT + 0.06)
            ui.set_axis_limits(self.__m_axis, -6.0, GoalCurve.MOST + 6.0)
            ui.set_axis_ticks(ways, (("0 %", 0.0), ("goal", 1.0), ("100 %", GoalCurve.PERFECT)))
            ui.set_axis_ticks(
                self.__m_axis, tuple((f"{line} %", float(line)) for line in CurveEditor.LINES))
            dash = GoalCurve.MOST / self.DASHES
            for place in range(self.DASHES):
                ui.draw_line(
                    (GoalCurve.GOAL[0], dash * place), (GoalCurve.GOAL[0], dash * (place + 0.6)),
                    parent=self.m_plot, color=DesktopTheme.s_Colour("MUTED"), thickness=0.0)
            self.__m_line: int = ui.add_line_series([0.0, 1.0], [0.0, 1.0], parent=self.__m_axis)
            with ui.theme() as look, ui.theme_component(ui.mvLineSeries):
                ui.add_theme_color(ui.mvPlotCol_Line, DesktopTheme.s_Colour("ACCENT"),
                                   category=ui.mvThemeCat_Plots)
                ui.add_theme_style(ui.mvPlotStyleVar_LineWeight, theme.m_px(2),
                                   category=ui.mvThemeCat_Plots)
            ui.bind_item_theme(self.__m_line, look)
            self.__m_marks: list[int] = [self.__m_dots(place) for place in range(len(self.DOTS))]
            self.__m_plain()
            with ui.item_handler_registry() as events:
                ui.add_item_clicked_handler(callback=lambda _s, given: self.m_click(
                    given[0], *ui.get_plot_mouse_pos()))
            ui.bind_item_handler_registry(self.m_plot, events)
            with ui.handler_registry():
                ui.add_mouse_release_handler(self.LEFT, callback=lambda: self.m_release())
            self.m_words: int = ui.add_text(
                CurveEditor.HINT, parent=parent, wrap=theme.m_px(self.WIDE),
                color=DesktopTheme.s_Colour("MUTED"))
            ui.bind_item_font(self.m_words, theme.m_font(11))
            below = ui.add_group(horizontal=True, parent=parent)
            self.m_fields: CurveFields = CurveFields(
                below, self.m_type, self.m_add, self.m_remove, theme)
            self.m_reset: int = theme.m_button(
                below, "Standard curve", lambda: self.__m_change(GoalCurve()), 110, 22, size=12,
                colour="TEXT")
            self.__m_draw()
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize CurvePlot: {exc}") from exc
        finally:
            pass

    def __m_dots(self, kind: int) -> int:
        """Return the round marks of the points that move (0) or of those that do not (1)."""
        try:
            ui, colour = self.__m_ui, DesktopTheme.s_Colour(("ACCENT_LIGHT", "SUCCESS")[kind])
            marks = ui.add_scatter_series([0.0], [0.0], parent=self.__m_axis)
            with ui.theme() as look, ui.theme_component(ui.mvScatterSeries):
                for part in ("MarkerFill", "MarkerOutline"):
                    ui.add_theme_color(getattr(ui, f"mvPlotCol_{part}"), colour,
                                       category=ui.mvThemeCat_Plots)
                for part, size in (("Marker", ui.mvPlotMarker_Circle),
                                   ("MarkerSize", self.__m_theme.m_px(self.DOTS[kind]))):
                    ui.add_theme_style(getattr(ui, f"mvPlotStyleVar_{part}"), size,
                                       category=ui.mvThemeCat_Plots)
            ui.bind_item_theme(marks, look)
            return int(marks)
        except Exception:
            raise
        finally:
            pass

    def __m_plain(self) -> bool:
        """Take frame and background away from the plot: only lines, as in today's window."""
        try:
            ui = self.__m_ui
            with ui.theme() as look, ui.theme_component(ui.mvPlot):
                for part, colour in (("FrameBg", ""), ("PlotBg", ""), ("PlotBorder", ""),
                                     ("AxisGrid", "BORDER"), ("AxisText", "DIM")):
                    ui.add_theme_color(
                        getattr(ui, f"mvPlotCol_{part}"),
                        DesktopTheme.s_Colour(colour) if colour else (0, 0, 0, 0),
                        category=ui.mvThemeCat_Plots)
                ui.add_theme_style(ui.mvPlotStyleVar_PlotPadding, 0, 4,
                                   category=ui.mvThemeCat_Plots)
            ui.bind_item_theme(self.m_plot, look)
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_draw(self) -> bool:
        """Put the curve into plot and fields; controls are made anew when points came or went."""
        try:
            ui, curve = self.__m_ui, self.m_curve
            places = range(len(curve.m_points))
            if len(self.m_points) != len(curve.m_points):
                for item in self.m_points.values():
                    ui.delete_item(item)
                self.m_points = {
                    place: ui.add_drag_point(
                        parent=self.m_plot, show_label=False, user_data=place, clamped=False,
                        callback=lambda sender, _v, place: self.m_drag(
                            place, *ui.get_value(sender)[:2]))
                    for place in places}
            for place, item in self.m_points.items():
                fixed = curve.m_is_fixed(place)
                ui.configure_item(
                    item, no_inputs=fixed,
                    color=DesktopTheme.s_Colour("SUCCESS" if fixed else "ACCENT_LIGHT"))
                ui.set_value(item, curve.m_points[place])
            ways, worths = (list(row) for row in zip(*curve.m_points, strict=True))
            ui.set_value(self.__m_line, [ways, worths])
            for kind, marks in enumerate(self.__m_marks):
                ui.set_value(marks, [[row[place] for place in places
                                      if curve.m_is_fixed(place) == bool(kind)]
                                     for row in (ways, worths)])
            beyond = sum(way > GoalCurve.GOAL[0] for way, _ in curve.m_points)
            lines = max(beyond, len(curve.m_points) - beyond - 2)  # without start and goal
            ui.configure_item(self.m_plot, height=self.__m_theme.m_px(
                self.PLOT_HIGH - max(0, lines - self.FEW) * (CurveFields.ROW + self.SPACE)))
            return self.m_fields.m_show(curve)
        except Exception:
            raise
        finally:
            pass

    def __m_say(self, problem: str = "") -> bool:
        """Show a problem, or how the curve is used."""
        try:
            self.__m_ui.set_value(self.m_words, problem or CurveEditor.HINT)
            self.__m_ui.configure_item(self.m_words, color=DesktopTheme.s_Colour(
                "WARNING" if problem else "MUTED"))
            return bool(problem)
        except Exception:
            raise
        finally:
            pass

    def m_show(self, curve: GoalCurve) -> bool:
        """Show a stored curve, unless a point is held."""
        try:
            if self.__m_before is not None or curve == self.m_curve:
                return False
            self.m_curve = curve
            self.__m_say()
            return self.__m_draw()
        except Exception:
            raise
        finally:
            pass

    def m_drag(self, place: int, way: float, worth: float) -> bool:
        """Move a point as far as GoalCurve allows."""
        try:
            if self.__m_before is None:
                self.__m_before = self.m_curve
            step = CurveEditor.WAY_STEP
            self.m_curve = self.m_curve.m_moved(
                place, step * round(way / step), float(round(worth)))
            return self.__m_draw()
        except Exception:
            raise
        finally:
            pass

    def m_release(self) -> bool:
        """The point was let go."""
        try:
            before, self.__m_before = self.__m_before, None
            return before is not None and self.__m_report(before)
        except Exception:
            raise
        finally:
            pass

    def m_nearest(self, way: float, worth: float) -> int:
        """Return the point that can be moved at a place of the plot; 0 without one."""
        try:
            wide, high = self.__m_ui.get_item_rect_size(self.m_plot)

            def Away(place: int) -> float:
                """Return about how many pixels a point is away."""
                there = self.m_curve.m_points[place]
                return max(abs(there[0] - way) * wide / GoalCurve.PERFECT,
                           abs(there[1] - worth) * high / GoalCurve.MOST)

            free = [place for place in range(len(self.m_curve.m_points))
                    if not self.m_curve.m_is_fixed(place)]
            nearest = min(free, key=Away)
            return nearest if Away(nearest) <= CurveEditor.REACH else 0
        except Exception:
            raise
        finally:
            pass

    def m_click(self, button: int, way: float, worth: float) -> bool:
        """Left on the line adds a point, right on a point removes it."""
        try:
            place = self.m_nearest(way, worth)
            if button == self.RIGHT:
                return bool(place) and self.m_remove(place)
            high = self.__m_ui.get_item_rect_size(self.m_plot)[1]
            away = abs(self.m_curve.m_worth(way) - worth) * high / GoalCurve.MOST
            if button != self.LEFT or place or away > CurveEditor.REACH:
                return False
            return self.m_add(CurveEditor.WAY_STEP * round(way / CurveEditor.WAY_STEP))
        except Exception:
            raise
        finally:
            pass

    def m_add(self, way: float) -> bool:
        """Add a point on the line."""
        try:
            return self.__m_change(self.m_curve.m_added(way)[0])
        except ValueError as exc:
            self.__m_say(str(exc))
            return False
        finally:
            pass

    def m_remove(self, place: int) -> bool:
        """Remove a point; its neighbours are joined by a straight line."""
        try:
            return self.__m_change(self.m_curve.m_without(place))
        except ValueError as exc:
            self.__m_say(str(exc))
            return False
        finally:
            pass

    def m_type(self, place: int, way: float, worth: float) -> str:
        """Take a typed point; returns why not, or an empty text."""
        try:
            before = self.m_curve
            self.__m_change(before.m_typed(place, way, worth))
            return "" if self.m_curve != before else str(self.__m_ui.get_value(self.m_words))
        except ValueError as exc:
            self.__m_say(str(exc))
            return str(exc)
        finally:
            pass

    def __m_change(self, curve: GoalCurve) -> bool:
        """Take another curve and report it."""
        try:
            before, self.m_curve = self.m_curve, curve
            return self.__m_report(before)
        except Exception:
            raise
        finally:
            pass

    def __m_report(self, before: GoalCurve) -> bool:
        """Hand over a changed curve; a refused one is put back."""
        try:
            problem = "" if self.m_curve == before else self.__m_on_change(self.m_curve)
            if problem:
                self.m_curve = before
            self.__m_say(problem)
            self.__m_draw()
            return not problem and self.m_curve != before
        except Exception:
            raise
        finally:
            pass
