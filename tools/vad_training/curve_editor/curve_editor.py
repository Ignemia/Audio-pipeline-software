"""A curve whose points can be dragged or typed."""

import tkinter as tk
from collections.abc import Callable
from typing import Any

from tools.app_log import AppLog
from tools.vad_training.curve_table import CurveTable
from tools.vad_training.goal_curve import GoalCurve
from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.torch_module_host import TorchModuleHost


class CurveEditor:
    """Left of the middle the way to the goal, right of it the way from the goal to 100 %.

    A point is dragged sideways to say when, and up or down to say how much. Its neighbours keep
    it in order. The change is reported when the mouse is released. A press on the line between
    two points adds one there, the right button removes one. Below, every point can be typed. The
    drawing fills its place.
    """

    SIZE: tuple[int, int] = (480, 240)  # until it has a place
    EDGES: tuple[int, int, int, int] = (48, 14, 18, 26)  # left, top, right, bottom
    LINES: tuple[int, ...] = (0, 25, 50, 75, 100, 125, 150)  # percent
    DOT: int = 8
    REACH: int = 24  # pixels around a point that take it
    WAY_STEP: float = 0.01
    EXAMPLE: float = 80.0  # goal that the words use
    HINT: str = ("Drag a point: sideways for when, up or down for how much. Click the line to add "
                 "a point, right-click one to remove it. Or type below.")

    def __init__(self, parent: Any, on_change: Callable[[GoalCurve], str], scale: float) -> None:
        """Build canvas, words and button; on_change returns why it is refused, or ""."""
        try:
            ui: Any = TorchModuleHost().m_require("customtkinter")
            self.__m_scale: float = scale
            self.__m_on_change: Callable[[GoalCurve], str] = on_change
            self.__m_held: int = 0  # the start never moves, so 0 is none
            self.__m_before: GoalCurve = GoalCurve()
            self.m_curve: GoalCurve = GoalCurve()
            self.__m_size: tuple[float, float] = self.SIZE
            self.m_frame: Any = ui.CTkFrame(parent, fg_color="transparent")
            self.m_frame.grid_columnconfigure(0, weight=1)
            self.m_frame.grid_rowconfigure(0, weight=1)
            wide, high = (round(size * scale) for size in self.SIZE)
            self.m_canvas: Any = tk.Canvas(
                self.m_frame, width=wide, height=high, bg=T.PANEL, highlightthickness=0,
                cursor="hand2",
            )
            self.m_canvas.grid(row=0, column=0, columnspan=2, sticky="nsew")
            self.m_canvas.bind(
                "<Configure>", lambda event: self.m_resize(event.width, event.height))
            self.m_canvas.bind("<Button-1>", lambda event: self.m_press(event.x, event.y))
            self.m_canvas.bind("<B1-Motion>", lambda event: self.m_drag(event.x, event.y))
            self.m_canvas.bind("<ButtonRelease-1>", lambda _: self.m_release())
            self.m_canvas.bind("<Button-3>", lambda event: self.m_press_right(event.x, event.y))
            self.m_words: Any = ui.CTkLabel(
                self.m_frame, text=self.HINT, font=T.s_Font(11), text_color=T.MUTED, anchor="w",
                justify="left", wraplength=560, height=20,
            )
            self.m_words.grid(row=1, column=0, columnspan=2, sticky="w")
            self.m_table: CurveTable = CurveTable(
                self.m_frame, self.m_type, self.m_add, self.m_remove)
            self.m_table.m_frame.grid(row=2, column=0, sticky="w", pady=(4, 0))
            self.m_reset: Any = ui.CTkButton(
                self.m_frame, text="Standard curve", command=self.m_standard, width=110,
                height=22, font=T.s_Font(11), fg_color=T.RAISED, hover_color=T.BORDER,
                text_color=T.TEXT,
            )
            self.m_reset.grid(row=2, column=1, sticky="se", pady=(4, 2))
            self.__m_draw()
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize CurveEditor: {exc}") from exc
        finally:
            pass

    def m_resize(self, wide: int, high: int) -> bool:
        """Use all the room there is, in pixels."""
        try:
            size = wide / self.__m_scale, high / self.__m_scale
            if size == self.__m_size:
                return False
            self.__m_size = size
            return self.__m_draw()
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_type(self, place: int, way: float, worth: float) -> str:
        """Take a typed point; returns why not, or an empty text."""
        try:
            before, self.m_curve = self.m_curve, self.m_curve.m_typed(place, way, worth)
            self.m_words.configure(text=self.HINT, text_color=T.MUTED)
            self.__m_report(before)
            return "" if self.m_curve != before else self.m_words.cget("text")
        except ValueError as exc:
            AppLog.s_Expected(exc, None)
            self.m_words.configure(text=str(exc), text_color=T.WARNING)
            return str(exc)
        finally:
            pass

    def m_place(self, way: float, worth: float) -> tuple[float, float]:
        """Return where a point of the curve lies on the canvas."""
        try:
            left, top, right, bottom = self.EDGES
            wide, high = self.__m_size[0] - left - right, self.__m_size[1] - top - bottom
            return ((left + wide * way / GoalCurve.PERFECT) * self.__m_scale,
                    (top + high * (1.0 - worth / GoalCurve.MOST)) * self.__m_scale)
        except Exception:
            raise
        finally:
            pass

    def __m_value(self, x: float, y: float) -> tuple[float, float]:
        """Return the point of the curve at a place on the canvas, in whole steps."""
        try:
            left, top, right, bottom = self.EDGES
            wide, high = self.__m_size[0] - left - right, self.__m_size[1] - top - bottom
            way = GoalCurve.PERFECT * (x / self.__m_scale - left) / wide
            worth = GoalCurve.MOST * (1.0 - (y / self.__m_scale - top) / high)
            return self.WAY_STEP * round(way / self.WAY_STEP), float(round(worth))
        except Exception:
            raise
        finally:
            pass

    def __m_draw(self) -> bool:
        """Draw grid, curve and points."""
        try:
            canvas, scale = self.m_canvas, self.__m_scale
            self.m_table.m_show(self.m_curve)
            font = (T.FONT, -round(12 * scale))
            canvas.delete("all")
            for worth in self.LINES:
                x, y = self.m_place(0.0, worth)
                canvas.create_line(x, y, self.m_place(GoalCurve.PERFECT, worth)[0], y,
                                   fill=T.BORDER)
                canvas.create_text(x - 4 * scale, y, text=f"{worth} %", anchor="e", fill=T.DIM,
                                   font=font)
            x, y = self.m_place(GoalCurve.GOAL[0], 0.0)
            canvas.create_line(x, y, x, self.m_place(1.0, GoalCurve.MOST)[1], fill=T.SUCCESS,
                               dash=(4, 3))
            for way, text, anchor in ((0.0, "0 %", "nw"), (1.0, "goal", "n"),
                                      (GoalCurve.PERFECT, "100 %", "ne")):
                canvas.create_text(self.m_place(way, 0.0)[0], y + 4 * scale, text=text,
                                   anchor=anchor, fill=T.MUTED, font=font)
            places = [self.m_place(*point) for point in self.m_curve.m_points]
            canvas.create_line(*[part for place in places for part in place], fill=T.ACCENT,
                               width=2 * scale)
            for number, (x, y) in enumerate(places):
                fixed, size = self.m_curve.m_is_fixed(number), self.DOT * scale
                size = size / 2 if fixed else size
                canvas.create_oval(
                    x - size, y - size, x + size, y + size, outline="",
                    fill=T.SUCCESS if fixed else T.TEXT if number == self.__m_held else (
                        T.ACCENT_LIGHT),
                )
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_describe(self) -> str:
        """Return in words what the held point says."""
        try:
            way, worth = self.m_curve.m_points[self.__m_held]
            goal, full = self.EXAMPLE, GoalCurve.FULL
            if way <= GoalCurve.GOAL[0]:
                return (f"{way:.0%} of the goal is worth {worth:.0f} %. "
                        f"For a goal of {goal:g} %: at {goal * way:.0f} %.")
            there = goal + (full - goal) * (way - 1.0)
            return (f"{way - 1.0:.0%} of the way from the goal to 100 %: {worth - full:+.0f} %. "
                    f"For a goal of {goal:g} %: at {there:.0f} %.")
        except Exception:
            raise
        finally:
            pass

    def m_show(self, curve: GoalCurve) -> bool:
        """Show a stored curve, unless a point is held."""
        try:
            if self.__m_held or curve == self.m_curve:
                return False
            self.m_curve = curve
            self.m_words.configure(text=self.HINT, text_color=T.MUTED)
            return self.__m_draw()
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def __m_nearest(self, x: float, y: float) -> int:
        """Return the point that can be moved at a place on the canvas; 0 without one."""
        try:
            def Away(number: int) -> float:
                """Return how far a point is from the mouse."""
                place = self.m_place(*self.m_curve.m_points[number])
                return max(abs(place[0] - x), abs(place[1] - y))

            free = [number for number in range(len(self.m_curve.m_points))
                    if not self.m_curve.m_is_fixed(number)]
            nearest = min(free, key=Away)
            return nearest if Away(nearest) <= self.REACH * self.__m_scale else 0
        except Exception:
            raise
        finally:
            pass

    def m_press(self, x: float, y: float) -> bool:
        """Take the nearest point that can be moved, or a new one on the line."""
        try:
            before, held = self.m_curve, self.__m_nearest(x, y)
            if not held:
                way, _ = self.__m_value(x, y)
                line = self.m_place(way, self.m_curve.m_worth(way))[1]
                if abs(line - y) > self.REACH * self.__m_scale:
                    return False
                try:
                    self.m_curve, held = self.m_curve.m_added(way)
                except ValueError as exc:
                    AppLog.s_Expected(exc, None)
                    self.m_words.configure(text=str(exc), text_color=T.WARNING)
                    return False
            self.__m_held, self.__m_before = held, before
            self.m_words.configure(text=self.__m_describe(), text_color=T.TEXT)
            return self.__m_draw()
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_press_right(self, x: float, y: float) -> bool:
        """Remove the point under the mouse."""
        try:
            place = 0 if self.__m_held else self.__m_nearest(x, y)
            return bool(place) and self.m_remove(place)
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_add(self, way: float) -> bool:
        """Add a point on the line; it can be moved then."""
        try:
            return self.__m_change(self.m_curve.m_added(way)[0])
        except ValueError as exc:
            AppLog.s_Expected(exc, None)
            self.m_words.configure(text=str(exc), text_color=T.WARNING)
            return False
        finally:
            pass

    def m_remove(self, place: int) -> bool:
        """Remove a point; its neighbours are joined by a straight line."""
        try:
            return self.__m_change(self.m_curve.m_without(place))
        except ValueError as exc:
            AppLog.s_Expected(exc, None)
            self.m_words.configure(text=str(exc), text_color=T.WARNING)
            return False
        finally:
            pass

    def __m_change(self, curve: GoalCurve) -> bool:
        """Take another curve and report it."""
        try:
            before, self.m_curve = self.m_curve, curve
            self.m_words.configure(text=self.HINT, text_color=T.MUTED)
            return self.__m_report(before)
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_drag(self, x: float, y: float) -> bool:
        """Move the point that is held."""
        try:
            if not self.__m_held:
                return False
            self.m_curve = self.m_curve.m_moved(self.__m_held, *self.__m_value(x, y))
            self.m_words.configure(text=self.__m_describe(), text_color=T.TEXT)
            return self.__m_draw()
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def __m_report(self, before: GoalCurve) -> bool:
        """Hand over a changed curve; a refused one is put back."""
        try:
            problem = "" if self.m_curve == before else self.__m_on_change(self.m_curve)
            if problem:
                self.m_curve = before
                self.m_words.configure(text=problem, text_color=T.WARNING)
            self.__m_draw()
            return not problem and self.m_curve != before
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_release(self) -> bool:
        """Let the point go; True when the curve was changed."""
        try:
            held, self.__m_held = self.__m_held, 0
            return bool(held) and self.__m_report(self.__m_before)
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_standard(self) -> bool:
        """Take the standard curve again."""
        try:
            return self.__m_change(GoalCurve())
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass
