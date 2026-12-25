"""The designer of the specialists' training: a program, its steps, and what became of them."""

from collections.abc import Callable
from pathlib import Path
from typing import Any

from tools.vad_training.evolution_run_store import EvolutionRunStore
from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.program_library import ProgramLibrary
from tools.vad_training.program_step import ProgramStep
from tools.vad_training.program_table import ProgramTable
from tools.vad_training.specialist_round import SpecialistRound
from tools.vad_training.step_editor import StepEditor
from tools.vad_training.step_progress import StepProgress
from tools.vad_training.torch_module_host import TorchModuleHost
from tools.vad_training.training_program import TrainingProgram
from tools.vad_training.window_memory import WindowMemory


class SpecialistsTab:
    """Above the program with its own Start and Stop, in the middle its table of rounds, below the
    picked step and its progress. Training starts by the button only.

    A change is used at once where a step has not begun. It is kept under the program's name only
    after Save.
    """

    START: str = "Start specialists"
    GO_ON: str = "Go on"
    STOP: str = "Stop specialists"
    RUNNERS: str = "specialists_runners"  # names in the window's memory
    PROGRAM: str = "specialists_program"

    def __init__(
        self, parent: Any, store: EvolutionRunStore, data_dir: Path, scale: float,
        on_message: Callable[[str], Any], memory: WindowMemory,
    ) -> None:
        """Build the page inside parent."""
        try:
            self.__m_ui: Any = TorchModuleHost().m_require("customtkinter")
            self.__m_round: SpecialistRound = SpecialistRound(store, data_dir)
            self.__m_library: ProgramLibrary = ProgramLibrary(self.__m_round.m_root)
            self.__m_on_message: Callable[[str], Any] = on_message
            self.__m_memory: WindowMemory = memory
            self.__m_picked: tuple[int, str] = (0, TrainingProgram.COLUMNS[0])
            self.__m_program: TrainingProgram = self.__m_first()
            self.m_frame: Any = self.__m_ui.CTkFrame(parent, fg_color="transparent")
            self.m_frame.grid_columnconfigure(1, weight=1)
            self.m_frame.grid_rowconfigure(3, weight=1)
            self.__m_build_bar()
            self.__m_table: ProgramTable = ProgramTable(self.m_frame, self.m_pick)
            self.__m_table.m_frame.grid(row=1, column=0, columnspan=2, sticky="ew")
            self.__m_build_rounds()
            self.__m_editor: StepEditor = StepEditor(self.m_frame, self.m_change, self.m_remove)
            self.__m_editor.m_frame.grid(row=3, column=0, sticky="nsew", padx=(0, 10))
            self.__m_progress: StepProgress = StepProgress(self.m_frame, store, scale)
            self.__m_progress.m_frame.grid(row=3, column=1, sticky="nsew")
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize SpecialistsTab: {exc}") from exc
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
        except ValueError:
            return ProgramLibrary.s_Standard(ProgramLibrary.STANDARD)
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
        """Program, its name, how long it takes, runners and the button."""
        try:
            ui = self.__m_ui
            bar = ui.CTkFrame(
                self.m_frame, fg_color=T.PANEL, corner_radius=12, border_width=1,
                border_color=T.BORDER,
            )
            bar.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 8))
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
            self.__m_runners.grid(row=0, column=6)
            self.__m_anew: Any = self.__m_button(bar, "From the beginning", self.m_anew, 130)
            self.__m_anew.grid(row=0, column=7, padx=(12, 0))
            self.__m_go: Any = ui.CTkButton(
                bar, text=self.START, command=self.m_press, height=32, width=140, corner_radius=8,
                font=T.s_Font(13, True), fg_color=T.ACCENT, hover_color=T.ACCENT_LIGHT,
            )
            self.__m_go.grid(row=0, column=8, padx=12)
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_build_rounds(self) -> bool:
        """The buttons for whole rounds, which act on the row of the picked cell."""
        try:
            line = self.__m_ui.CTkFrame(self.m_frame, fg_color="transparent")
            line.grid(row=2, column=0, columnspan=2, sticky="w", pady=(6, 8))
            for place, (text, action) in enumerate((
                ("Add round", "add"), ("Copy round", "copy"), ("Move up", "up"),
                ("Move down", "down"), ("Remove round", "remove"),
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
        except Exception:
            return False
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
            if self.__m_is_played() and not self.__m_round.m_is_complete():
                problem = self.__m_round.m_change(program)
                if problem:
                    self.__m_on_message(problem)
                    return problem
            self.__m_program = program
            self.m_refresh()
            return ""
        except Exception as exc:
            return f"This cannot be changed: {exc}"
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
        except (IndexError, KeyError, ValueError):
            return False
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
        """Add, copy, move or remove the round of the picked cell."""
        try:
            made, (place, column) = self.__m_copy(), self.__m_picked
            rows, repeats, before = made.m_rows, made.m_repeats, self.__m_picked
            if action == "add":
                place = min(place + 1, len(rows)) if rows else 0
                rows.insert(place, {})
                repeats.insert(place, 1)
            elif not rows:
                return False
            elif action == "copy":
                rows.insert(place + 1, dict(rows[place]))
                repeats.insert(place + 1, repeats[place])
                place += 1
            elif action == "remove":
                del rows[place], repeats[place]
                place = max(0, min(place, len(rows) - 1))
            else:
                other = place + (-1 if action == "up" else 1)
                if not 0 <= other < len(rows):
                    return False
                rows[place], rows[other] = rows[other], rows[place]
                repeats[place], repeats[other] = repeats[other], repeats[place]
                place = other
            self.__m_picked = (place, column)
            if self.m_change(made):
                self.__m_picked = before
                return False
            return True
        except Exception:
            return False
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
            self.__m_memory.m_set(self.PROGRAM, name)
            return self.m_refresh()
        except ValueError as exc:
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
            self.__m_on_message(str(exc))
            return False
        finally:
            pass

    def m_press(self) -> bool:
        """The button: start, go on or stop, whichever it says."""
        try:
            return self.m_stop() if self.__m_round.m_is_active() else self.m_start()
        except Exception:
            return False
        finally:
            pass

    def m_anew(self) -> bool:
        """Play the program from its first round, though it is not complete."""
        try:
            return self.m_start(True)
        except Exception:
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
            self.__m_on_message(f"Could not start: {exc}")
            return False
        finally:
            pass

    def m_stop(self) -> bool:
        """Stop; the next start goes on from there."""
        try:
            self.__m_on_message("Every specialist saves itself, then stops. 'Go on' continues.")
            return self.__m_round.m_stop()
        except Exception:
            return False
        finally:
            pass

    def __m_say_time(self, rows: list[dict[str, dict[str, Any]]], open_: bool) -> bool:
        """Say how long the program takes, and where it stands."""
        try:
            runners = int(self.__m_runners.get())
            total = self.__m_program.m_minutes(runners)
            text = f"About {self.s_Time(total)} with {runners} runner{'s' if runners > 1 else ''}"
            if open_:
                left = [number for number, steps in enumerate(rows)
                        if any(row["state"] != SpecialistRound.FINISHED for row in steps.values())]
                if left:
                    count = len(rows)
                    text = (f"Round {left[0] + 1} of {count} \u00b7 at most "
                            f"{self.s_Time(self.__m_program.m_minutes(runners, left[0]))} left")
            self.__m_time.configure(text=text)
            return True
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def s_Time(minutes: float) -> str:
        """Return minutes in words."""
        try:
            hours, rest = divmod(round(minutes), 60)
            return f"{hours} h {rest} min" if hours else f"{rest} min"
        except Exception:
            return ""
        finally:
            pass

    def m_refresh(self) -> bool:
        """Show the newest state of every step."""
        try:
            busy, played = self.__m_round.m_is_active(), self.__m_is_played()
            rows = self.__m_round.m_rows() if played else []
            begun = any(row["state"] != SpecialistRound.WAITING
                        for steps in rows for row in steps.values())
            open_ = begun and any(row["state"] != SpecialistRound.FINISHED
                                  for steps in rows for row in steps.values())
            self.__m_go.configure(
                text=self.STOP if busy else self.GO_ON if open_ else self.START,
                fg_color=T.RAISED if busy else T.ACCENT,
                hover_color=T.BORDER if busy else T.ACCENT_LIGHT,
            )
            if open_ and not busy:
                self.__m_anew.grid()
            else:
                self.__m_anew.grid_remove()
            self.__m_say_time(rows, open_)
            place, column = self.__m_picked
            self.__m_table.m_show(self.__m_program, rows, self.__m_picked)
            if self.__m_program.m_rows:
                _, _, steps = ProgramTable.s_Now(self.__m_program, rows, place)
                row = steps.get(column)
            else:
                row = None
            begun_row = row if row and row["state"] != SpecialistRound.WAITING else None
            self.__m_editor.m_show(self.__m_program, self.__m_picked)
            return self.__m_progress.m_show(self.__m_program, rows, column, begun_row)
        except Exception as exc:
            self.__m_on_message(f"Could not read the specialists: {exc}")
            return False
        finally:
            pass
