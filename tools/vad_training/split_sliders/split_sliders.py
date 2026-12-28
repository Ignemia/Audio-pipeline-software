"""Sliders for values that share one sum."""

from collections.abc import Callable
from typing import Any

from tools.app_log import AppLog
from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.split_sliders.utils import Split_Fit, Split_Move, Split_Round
from tools.vad_training.torch_module_host import TorchModuleHost


class SplitSliders:
    """Moving one slider moves the others, so the sum stays. A locked value stays where it is.

    The others keep their ratio to each other. While the mouse is down, all are worked out from
    where they were when it was pressed, so moving back restores them. The change is reported
    when the mouse is released. Locks last as long as the window, or until other values are shown.

    A part is (name, label, colour, least, most). They are drawn below each other, or side by
    side without labels when a width is given.
    """

    LOCK: str = "Lock"
    LOCKED: str = "Locked"
    STUCK: str = "Unlock another value: nothing can make room for this one."
    HEIGHT: int = 16
    GAP: int = 8

    def __init__(
        self, parent: Any, parts: tuple[tuple[str, str, str, float, float], ...], total: float,
        step: float, on_change: Callable[[dict[str, float]], str], unit: str = "", wide: int = 0,
        rest: str = "",
    ) -> None:
        """Build the sliders; on_change returns why the values are refused, or an empty text.

        rest names a value that gives and takes alone when another one moves, unless it is locked.
        """
        try:
            self.__m_ui: Any = TorchModuleHost().m_require("customtkinter")
            self.__m_total: float = total
            self.__m_step: float = step
            self.__m_unit: str = unit
            self.__m_rest: str = rest
            self.__m_on_change: Callable[[dict[str, float]], str] = on_change
            self.__m_limits: dict[str, tuple[float, float]] = {
                name: (least, most) for name, _, _, least, most in parts}
            self.__m_colours: dict[str, str] = {part[0]: part[2] for part in parts}
            self.__m_given: dict[str, float] = {}
            self.__m_start: dict[str, float] | None = None  # when the mouse was pressed
            self.m_values: dict[str, float] = {}
            self.m_locked: set[str] = set()
            self.m_cells: dict[str, Any] = {}
            self.m_numbers: dict[str, Any] = {}
            self.m_sliders: dict[str, Any] = {}
            self.m_locks: dict[str, Any] = {}
            self.m_frame: Any = self.__m_ui.CTkFrame(parent, fg_color="transparent")
            if not wide:
                self.m_frame.grid_columnconfigure(0, weight=1)
            for place, (name, label, *_) in enumerate(parts):
                self.__m_build(name, label, place, wide)
            self.m_problem: Any = self.__m_ui.CTkLabel(
                self.m_frame, text="", font=T.s_Font(11), text_color=T.WARNING, anchor="w",
                justify="left", wraplength=300, height=14,
            )
            self.m_problem.grid(row=len(parts), column=0, columnspan=len(parts), sticky="ew")
            self.m_problem.grid_remove()
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize SplitSliders: {exc}") from exc
        finally:
            pass

    def __m_build(self, name: str, label: str, place: int, wide: int) -> bool:
        """Make label, number, lock and slider of one value."""
        try:
            ui, look = self.__m_ui, {"width": wide} if wide else {}
            cell = ui.CTkFrame(self.m_frame, fg_color="transparent", **look)
            cell.grid(row=0 if wide else place, column=place if wide else 0, sticky="ew",
                      padx=(0, self.GAP if wide else 0), pady=(0, 0 if wide else self.GAP))
            cell.grid_columnconfigure(0, weight=1)
            if not wide:
                ui.CTkLabel(cell, text=label, font=T.s_Font(12), text_color=T.TEXT, anchor="w",
                            height=22).grid(row=0, column=0, sticky="w")
            number = ui.CTkLabel(cell, text="", font=T.s_Font(12, True), text_color=T.TEXT,
                                 height=22)
            number.grid(row=0, column=0 if wide else 1, sticky="w" if wide else "e", padx=(0, 6))
            lock = ui.CTkButton(
                cell, text=self.LOCK, command=lambda: self.m_lock(name), width=50, height=20,
                font=T.s_Font(10), fg_color=T.RAISED, hover_color=T.BORDER, text_color=T.MUTED,
            )
            lock.grid(row=0, column=2, sticky="e")
            slider = ui.CTkSlider(
                cell, from_=self.__m_limits[name][0], to=self.__m_limits[name][1],
                height=self.HEIGHT, fg_color=T.RAISED,
                command=lambda value: self.m_slide(name, value), **look,
            )
            slider.grid(row=1, column=0, columnspan=3, sticky="ew", pady=(2, 0))
            slider.bind("<ButtonRelease-1>", lambda _: self.m_release())
            self.m_cells[name], self.m_numbers[name] = cell, number
            self.m_locks[name], self.m_sliders[name] = lock, slider
            return self.__m_paint(name)
        except Exception:
            raise
        finally:
            pass

    def __m_paint(self, name: str) -> bool:
        """Show whether a value is locked."""
        try:
            held = name in self.m_locked
            colour = T.BORDER if held else self.__m_colours[name]
            self.m_sliders[name].configure(
                state="disabled" if held else "normal", progress_color=colour,
                button_color=colour, button_hover_color=T.BORDER if held else T.TEXT,
            )
            self.m_locks[name].configure(
                text=self.LOCKED if held else self.LOCK, fg_color=T.ACCENT if held else T.RAISED,
                text_color=T.TEXT if held else T.MUTED,
            )
            return held
        except Exception:
            raise
        finally:
            pass

    def __m_draw(self, values: dict[str, float]) -> bool:
        """Put values into sliders and numbers."""
        try:
            self.m_values = values
            for name, value in values.items():
                self.m_sliders[name].set(value)
                self.m_numbers[name].configure(text=f"{value:,.0f}{self.__m_unit}")
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_say(self, text: str) -> bool:
        """Show a problem; without one the line takes no room."""
        try:
            self.m_problem.configure(text=text)
            if text:
                self.m_problem.grid()
            else:
                self.m_problem.grid_remove()
            return bool(text)
        except Exception:
            raise
        finally:
            pass

    def m_show(self, values: dict[str, float], anew: bool = False) -> bool:
        """Show stored values, scaled to the sum; parts that are not among them are hidden.

        anew says they belong to something else, so the locks are opened. Nothing changes while
        a slider is held.
        """
        try:
            if self.__m_start is not None or (values == self.__m_given and not anew):
                return False
            if anew:
                self.m_locked.clear()
                self.__m_say("")
            for name, cell in self.m_cells.items():
                if name in values:
                    cell.grid()
                else:
                    cell.grid_remove()
                self.__m_paint(name)
            self.__m_given = dict(values)
            fitted = Split_Fit(values, self.__m_total, self.__m_limits)
            return self.__m_draw(Split_Round(fitted, self.__m_step, self.__m_limits))
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_lock(self, name: str) -> bool:
        """Lock a value or open it again; returns whether it is locked now."""
        try:
            self.m_locked.symmetric_difference_update({name})
            self.__m_say("")
            return self.__m_paint(name)
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_slide(self, name: str, value: float) -> bool:
        """A slider is being moved: the others follow."""
        try:
            if self.__m_start is None:
                self.__m_start = dict(self.m_values)
            held, free = self.m_locked, set(self.m_values) - self.m_locked - {name}
            if self.__m_rest in free:
                held = set(self.m_values) - {name, self.__m_rest}
            self.__m_say("" if free else self.STUCK)
            return self.__m_draw(Split_Move(
                self.__m_start, name, float(value), held, self.__m_step, self.__m_limits))
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_release(self) -> bool:
        """The mouse was released: hand over the values; refused ones are put back."""
        try:
            before, self.__m_start = self.__m_start, None
            if before is None or before == self.m_values:
                return False
            problem = self.__m_on_change(dict(self.m_values))
            if problem:
                self.__m_draw(before)
            return not self.__m_say(problem)
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass
