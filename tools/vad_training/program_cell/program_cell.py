"""One place in the table of stages: a step, or a + where one can be added."""

from collections.abc import Callable
from typing import Any

from tools.vad_training.goal_points import GoalPoints
from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.program_step import ProgramStep
from tools.vad_training.specialist_round import SpecialistRound
from tools.vad_training.torch_module_host import TorchModuleHost


class ProgramCell:
    """Method and minutes above, what came of it below, and how far it is as a thin bar."""

    WIDTH: int = 150
    HEIGHT: int = 56

    def __init__(self, parent: Any, on_click: Callable[[], Any]) -> None:
        """Build the cell; it is updated in place."""
        try:
            ui: Any = TorchModuleHost().m_require("customtkinter")
            self.m_frame: Any = ui.CTkFrame(
                parent, width=self.WIDTH, height=self.HEIGHT, corner_radius=8, border_width=1,
                fg_color=T.RAISED, border_color=T.BORDER,
            )
            self.m_frame.grid_propagate(False)
            self.m_frame.grid_columnconfigure(0, weight=1)
            self.__m_name: Any = ui.CTkLabel(
                self.m_frame, text="", font=T.s_Font(12, True), anchor="w", height=18
            )
            self.__m_time: Any = ui.CTkLabel(
                self.m_frame, text="", font=T.s_Font(11), text_color=T.TEXT, anchor="e", height=18
            )
            self.__m_words: Any = ui.CTkLabel(
                self.m_frame, text="", font=T.s_Font(11), anchor="w", height=14
            )
            self.__m_bar: Any = ui.CTkProgressBar(self.m_frame, height=4, fg_color=T.BORDER)
            self.__m_shown: Any = None  # drawing takes time: only what changed is drawn
            self.__m_plus: Any = ui.CTkLabel(
                self.m_frame, text="+", font=T.s_Font(14), text_color=T.MUTED
            )
            self.__m_name.grid(row=0, column=0, sticky="w", padx=(10, 2), pady=(6, 0))
            self.__m_time.grid(row=0, column=1, sticky="e", padx=(2, 10), pady=(6, 0))
            self.__m_words.grid(row=1, column=0, columnspan=2, sticky="w", padx=10)
            self.__m_bar.grid(row=2, column=0, columnspan=2, sticky="ew", padx=10, pady=(2, 0))
            for widget in (self.m_frame, self.__m_name, self.__m_time, self.__m_words,
                           self.__m_plus):
                widget.bind("<Button-1>", lambda _: on_click())
                widget.configure(cursor="hand2")
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize ProgramCell: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Words(step: ProgramStep, row: dict[str, Any] | None) -> tuple[str, str]:
        """Return in a few words how a step stands, and their colour."""
        try:
            values = {} if row is None else row["values"]
            goal = step.m_goals.m_words(values)
            if row is None or row["state"] == SpecialistRound.WAITING:
                return goal or "waits", T.MUTED
            title, colour = T.STATES.get(row["state"], T.STATES["failed"])
            count, over = row["round"], row["over"]
            rounds = f"round {count}"
            if over:
                words, colour = {
                    "met": (f"reached in {rounds}" if count else "reached already", T.SUCCESS),
                    "limit": (f"gave up after {rounds}", T.WARNING),
                    "failed": ("failed, left out", T.WARNING),
                }.get(over, ("", T.SUCCESS))
                points = step.m_goals.m_points(values)
                number = "" if row["right"] is None else f"{100.0 * row['right']:.1f} %"
                if points is not None:
                    number = "" if over == "met" else GoalPoints.s_Words(*points)
                return " \u00b7 ".join(part for part in (words or "done", number) if part), colour
            if row.get("smaller"):
                rounds = "shrinking"
            if row["state"] == SpecialistRound.AGAIN and step.m_goals.m_is_met(values):
                return "reached, shrinks next", colour
            word = rounds if row["state"] in ("running", SpecialistRound.AGAIN) else (
                title.lower()
            )
            return " \u00b7 ".join(part for part in (word, goal) if part), colour
        except (KeyError, TypeError):
            return "", T.MUTED
        finally:
            pass

    def m_show(self, step: ProgramStep | None, row: dict[str, Any] | None, picked: bool) -> bool:
        """Show a step with its row from SpecialistRound, or the +."""
        try:
            words, tone = ("", "") if step is None else self.s_Words(step, row)
            now = (row["step"] if row else step, words, tone, row and row["progress"], picked)
            if now == self.__m_shown:
                return True
            self.__m_shown = now
            self.m_frame.configure(
                border_color=T.ACCENT if picked else T.BORDER,
                fg_color=T.PANEL if step is None else T.RAISED,
            )
            parts = (self.__m_name, self.__m_time, self.__m_words, self.__m_bar)
            if step is None:
                for part in parts:
                    part.grid_remove()
                self.__m_plus.place(relx=0.5, rely=0.5, anchor="center")
                return True
            self.__m_plus.place_forget()
            step = row["step"] if row else step
            name, colour = T.METHODS[step.m_method.value]
            time = f"{step.m_minutes:g} min" if step.m_time() else ""
            self.__m_name.configure(text=name, text_color=colour)
            self.__m_time.configure(text=time)
            self.__m_words.configure(text=words, text_color=tone)
            self.__m_bar.configure(progress_color=tone)
            self.__m_bar.set(row["progress"] if row else 0.0)
            for part in parts:
                part.grid()
            return True
        except Exception:
            return False
        finally:
            pass
