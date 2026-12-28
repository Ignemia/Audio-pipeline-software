"""The page "Settings" of the specialists' application: programs, runners, stages and goals."""

from collections.abc import Callable
from typing import Any

from tools.app_log import AppLog
from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.program_library import ProgramLibrary
from tools.vad_training.program_step import ProgramStep
from tools.vad_training.program_table import ProgramTable
from tools.vad_training.specialist_round import SpecialistRound
from tools.vad_training.step_editor import StepEditor
from tools.vad_training.torch_module_host import TorchModuleHost
from tools.vad_training.training_program import TrainingProgram
from tools.vad_training.window_memory import WindowMemory


class StagesPage:
    """Above the program and its runners, in the middle its table of stages, below the picked step.

    A change is used at once, also while the program trains; stages that are over stay as they
    were. It is kept under the program's name only after Save.
    """

    RUNNERS: str = "runners"  # names in the window's memory
    PROGRAM: str = "program"

    def __init__(
        self, parent: Any, special: SpecialistRound, on_message: Callable[[str], Any],
        memory: WindowMemory,
    ) -> None:
        """Build the page inside parent."""
        try:
            self.__m_ui: Any = TorchModuleHost().m_require("customtkinter")
            self.__m_round: SpecialistRound = special
            self.__m_library: ProgramLibrary = ProgramLibrary(self.__m_round.m_root)
            self.__m_on_message: Callable[[str], Any] = on_message
            self.__m_memory: WindowMemory = memory
            self.__m_picked: tuple[int, str] = (0, TrainingProgram.COLUMNS[0])
            self.__m_program: TrainingProgram = self.__m_first()
            self.m_frame: Any = self.__m_ui.CTkFrame(parent, fg_color="transparent")
            self.m_frame.grid_columnconfigure(0, weight=1)
            self.m_frame.grid_rowconfigure(1, weight=1)
            self.__m_build_bar()
            self.__m_table: ProgramTable = ProgramTable(self.m_frame, self.m_pick)
            self.__m_table.m_frame.grid(row=1, column=0, sticky="nsew")
            self.__m_build_stages()
            self.__m_editor: StepEditor = StepEditor(self.m_frame, self.m_change, self.m_remove)
            self.__m_editor.m_frame.grid(row=3, column=0, sticky="ew")
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize StagesPage: {exc}") from exc
        finally:
            pass

    def __m_first(self) -> TrainingProgram:
        """Return the program to begin with: the one played last, else the one picked last."""
        try:
            now = self.__m_round.m_program()
            if now is not None:
                return now
            name = str(self.__m_memory.m_get(self.PROGRAM, ProgramLibrary.STANDARD))
            return self.__m_library.m_load(name)
        except ValueError as exc:
            return AppLog.s_Expected(exc, ProgramLibrary.s_Standard(ProgramLibrary.STANDARD))
        finally:
            pass

    def __m_button(self, parent: Any, text: str, command: Callable[[], Any], width: int) -> Any:
        """Return a plain button."""
        try:
            return self.__m_ui.CTkButton(
                parent, text=text, command=command, height=28, width=width, corner_radius=8,
                font=T.s_Font(12), fg_color=T.RAISED, hover_color=T.BORDER, text_color=T.TEXT,
            )
        except Exception:
            raise
        finally:
            pass

    def __m_menu(self, parent: Any, values: list[str], width: int, command: Any = None) -> Any:
        """Return a choice."""
        try:
            return self.__m_ui.CTkOptionMenu(
                parent, values=values, width=width, height=30, fg_color=T.RAISED,
                button_color=T.RAISED, button_hover_color=T.ACCENT, font=T.s_Font(13),
                dropdown_fg_color=T.RAISED, command=command,
            )
        except Exception:
            raise
        finally:
            pass

    def __m_build_bar(self) -> bool:
        """Program, its name, how long it takes, and runners."""
        try:
            ui = self.__m_ui
            bar = ui.CTkFrame(
                self.m_frame, fg_color=T.PANEL, corner_radius=12, border_width=1,
                border_color=T.BORDER,
            )
            bar.grid(row=0, column=0, sticky="ew", pady=(0, 8))
            bar.grid_columnconfigure(4, weight=1)
            ui.CTkLabel(bar, text="Program", font=T.s_Font(12), text_color=T.MUTED).grid(
                row=0, column=0, padx=(14, 6), pady=8
            )
            self.__m_names: Any = self.__m_menu(bar, self.__m_library.m_names(), 220, self.m_open)
            self.__m_names.set(self.__m_program.m_name)
            self.__m_names.grid(row=0, column=1)
            self.__m_name: Any = ui.CTkEntry(
                bar, width=170, height=30, font=T.s_Font(12), fg_color=T.RAISED,
                border_color=T.BORDER,
            )
            self.__m_name.insert(0, self.__m_program.m_name)
            self.__m_name.bind("<Configure>", lambda _: self.__m_name.xview_moveto(0.0), add="+")
            self.__m_name.grid(row=0, column=2, padx=(8, 6))
            self.__m_button(bar, "Save", self.m_save, 60).grid(row=0, column=3)
            self.__m_time: Any = ui.CTkLabel(
                bar, text="", font=T.s_Font(12), text_color=T.MUTED, anchor="center"
            )
            self.__m_time.grid(row=0, column=4, sticky="ew", padx=10)
            ui.CTkLabel(bar, text="Runners", font=T.s_Font(12), text_color=T.MUTED).grid(
                row=0, column=5, padx=(4, 6)
            )
            counts = [str(count + 1) for count in range(len(TrainingProgram.SOUNDS))]
            self.__m_runners: Any = self.__m_menu(bar, counts, 52)
            kept = str(self.__m_memory.m_get(self.RUNNERS, SpecialistRound.RUNNERS))
            self.__m_runners.set(kept if kept in counts else str(SpecialistRound.RUNNERS))
            self.__m_runners.grid(row=0, column=6, padx=(0, 14))
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_build_stages(self) -> bool:
        """The buttons for whole stages, which act on the row of the picked cell."""
        try:
            line = self.__m_ui.CTkFrame(self.m_frame, fg_color="transparent")
            line.grid(row=2, column=0, sticky="w", pady=(6, 8))
            for place, (text, action) in enumerate((
                ("Add stage", "add"), ("Copy stage", "copy"), ("Move up", "up"),
                ("Move down", "down"), ("Remove stage", "remove"),
            )):
                button = self.__m_button(line, text, lambda action=action: self.m_rows(action), 108)
                button.grid(row=0, column=place, padx=(0, 8))
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_is_played(self) -> bool:
        """True when the program shown is the newest started one, as it is played."""
        try:
            now = self.__m_round.m_program()
            return now is not None and now.m_to_dict() == self.__m_program.m_to_dict()
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def __m_copy(self) -> TrainingProgram:
        """Return a copy of the program that may be changed."""
        try:
            return TrainingProgram.s_FromDict(self.__m_program.m_to_dict())
        except Exception:
            raise
        finally:
            pass

    def m_change(self, program: TrainingProgram) -> str:
        """Use a changed program; returns why that is not possible, or an empty text."""
        try:
            if self.__m_is_played():
                problem = self.__m_round.m_change(program)
                if problem and not self.__m_round.m_is_complete():
                    self.__m_on_message(problem)
                    return problem
            self.__m_program = program
            self.m_refresh()
            return ""
        except Exception as exc:
            return AppLog.s_Handled(exc, f"This cannot be changed: {exc}")
        finally:
            pass

    def m_choice(self) -> tuple[dict[str, Any], str]:
        """Return the program as it is shown, and the number of runners."""
        try:
            return self.__m_program.m_to_dict(), str(self.__m_runners.get())
        except Exception:
            raise
        finally:
            pass

    def m_set_runners(self, count: str) -> bool:
        """Show another number of runners; it counts from the next start on."""
        try:
            self.__m_runners.set(count)
            return True
        except Exception:
            raise
        finally:
            pass

    def m_put(self, raw: dict[str, Any]) -> str:
        """Show an earlier program again; returns why not, or an empty text.

        One of the same name replaces the one that is played, any other is only shown.
        """
        try:
            program, (place, column) = TrainingProgram.s_FromDict(raw), self.__m_picked
            if program.m_name == self.__m_program.m_name:
                problem = self.m_change(program)
                if problem:
                    return problem
            self.__m_program = program
            self.__m_picked = (max(0, min(place, len(program.m_rows) - 1)), column)
            self.__m_name.delete(0, "end")
            self.__m_name.insert(0, program.m_name)
            self.__m_memory.m_set(self.PROGRAM, program.m_name)
            return ""
        except ValueError as exc:
            return AppLog.s_Handled(exc, str(exc))
        finally:
            pass

    def m_pick(self, place: int, column: str) -> bool:
        """Click on a cell: show its step; an empty one gets a step like the one above it."""
        try:
            made, before = self.__m_copy(), self.__m_picked
            self.__m_picked = (place, column)
            if column in made.m_rows[place]:
                return self.m_refresh()
            above = [row[column] for row in made.m_rows[:place] if column in row]
            first = TrainingProgram.METHODS[column]
            hybrid = ProgramStep()
            step = above[-1] if above else (
                hybrid if hybrid.m_method in first else ProgramStep(first[0])
            )
            made.m_rows[place][column] = step
            if self.m_change(made):
                self.__m_picked = before
                return False
            return True
        except (IndexError, KeyError, ValueError) as exc:
            return AppLog.s_Expected(exc, False)
        finally:
            pass

    def m_remove(self) -> bool:
        """Take the picked step out."""
        try:
            made, (place, column) = self.__m_copy(), self.__m_picked
            if made.m_rows[place].pop(column, None) is None:
                return False
            return not self.m_change(made)
        except IndexError:
            return False
        finally:
            pass

    def m_rows(self, action: str) -> bool:
        """Add, copy, move or remove the stage of the picked cell."""
        try:
            made, (place, column) = self.__m_copy(), self.__m_picked
            rows, before = made.m_rows, self.__m_picked
            if action == "add":
                place = min(place + 1, len(rows)) if rows else 0
                rows.insert(place, {})
            elif not rows:
                return False
            elif action == "copy":
                rows.insert(place + 1, dict(rows[place]))
                place += 1
            elif action == "remove":
                del rows[place]
                place = max(0, min(place, len(rows) - 1))
            else:
                other = place + (-1 if action == "up" else 1)
                if not 0 <= other < len(rows):
                    return False
                rows[place], rows[other] = rows[other], rows[place]
                place = other
            self.__m_picked = (place, column)
            if self.m_change(made):
                self.__m_picked = before
                return False
            return True
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_open(self, name: str) -> bool:
        """Show another program; the one that is played is shown as it is played."""
        try:
            now = self.__m_round.m_program()
            chosen = now if now is not None and now.m_name == name else None
            self.__m_program = chosen or self.__m_library.m_load(name)
            self.__m_picked = (0, self.__m_picked[1])
            self.__m_name.delete(0, "end")
            self.__m_name.insert(0, name)
            self.__m_name.xview_moveto(0.0)
            self.__m_memory.m_set(self.PROGRAM, name)
            return self.m_refresh()
        except ValueError as exc:
            AppLog.s_Expected(exc, None)
            self.__m_on_message(f"'{name}' cannot be opened: {exc}")
            return False
        finally:
            pass

    def m_save(self) -> bool:
        """Keep the program under the name in the field."""
        try:
            made = self.__m_copy()
            made.m_name = self.__m_name.get()
            self.__m_library.m_save(made)
            self.__m_program = made
            self.__m_names.configure(values=self.__m_library.m_names())
            self.__m_names.set(made.m_name)
            self.__m_memory.m_set(self.PROGRAM, made.m_name)
            self.__m_on_message(f"Saved as '{made.m_name}'.")
            return self.m_refresh()
        except (OSError, ValueError) as exc:
            AppLog.s_Expected(exc, None)
            self.__m_on_message(str(exc))
            return False
        finally:
            pass

    def m_start(self, again: bool = False) -> bool:
        """Play the program shown; says why when that is not possible."""
        try:
            runners = int(self.__m_runners.get())
            self.__m_memory.m_set(self.RUNNERS, runners)
            problem = self.__m_round.m_start(runners, self.__m_copy(), again)
            self.__m_on_message(problem or "The specialists train, even if you close this window.")
            self.m_refresh()
            return not problem
        except Exception as exc:
            AppLog.s_Failed(exc)
            self.__m_on_message(f"Could not start: {exc}")
            return False
        finally:
            pass

    def m_state(self) -> tuple[bool, bool]:
        """Return whether Start would go on with the program shown, and whether it ever began."""
        try:
            rows = self.__m_round.m_rows() if self.__m_is_played() else []
            states = [row["state"] for steps in rows for row in steps.values()]
            begun = any(state != SpecialistRound.WAITING for state in states)
            return begun and not self.__m_round.m_is_complete(), begun
        except Exception as exc:
            return AppLog.s_Handled(exc, (False, False))
        finally:
            pass

    def __m_say_time(self, rows: list[dict[str, dict[str, Any]]]) -> bool:
        """Say how long the program takes at least, and where it stands."""
        try:
            runners = int(self.__m_runners.get())
            left = [number for number, steps in enumerate(rows)
                    if any(row["state"] != SpecialistRound.FINISHED for row in steps.values())]
            if rows and not left:
                text = "Complete: every goal is reached or was given up"
            else:
                first = left[0] if rows else 0
                least = self.s_Time(self.__m_program.m_minutes(runners, first))
                text = f"One round of everything takes {least}"
                if first:
                    text = f"Stage {first + 1} of {len(rows)} \u00b7 at least {least} left"
            self.__m_time.configure(text=text)
            return True
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    @staticmethod
    def s_Time(minutes: float) -> str:
        """Return minutes in words."""
        try:
            hours, rest = divmod(round(minutes), 60)
            return f"{hours} h {rest} min" if hours else f"{rest} min"
        except Exception as exc:
            return AppLog.s_Handled(exc, "")
        finally:
            pass

    def m_refresh(self) -> bool:
        """Show the newest state of every step."""
        try:
            rows = self.__m_round.m_rows() if self.__m_is_played() else []
            names = self.__m_library.m_names()
            if names != self.__m_names.cget("values"):
                self.__m_names.configure(values=names)
            self.__m_names.set(self.__m_program.m_name)
            self.__m_say_time(rows)
            place, column = self.__m_picked
            self.__m_table.m_show(self.__m_program, rows, self.__m_picked)
            row = rows[place].get(column) if place < len(rows) else None
            return self.__m_editor.m_show(self.__m_program, self.__m_picked,
                                          row["values"] if row else None)
        except Exception as exc:
            AppLog.s_Failed(exc)
            self.__m_on_message(f"Could not read the specialists: {exc}")
            return False
        finally:
            pass
