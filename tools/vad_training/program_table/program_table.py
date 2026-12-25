"""The table of a training program: rounds down, networks across."""

from collections.abc import Callable
from typing import Any

from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.program_cell import ProgramCell
from tools.vad_training.specialist_round import SpecialistRound
from tools.vad_training.torch_module_host import TorchModuleHost
from tools.vad_training.training_program import TrainingProgram


class ProgramTable:
    """Clicking a cell picks its step, clicking a + adds one. A repeated round is one row, which
    shows the repetition that is at work.
    """

    HEIGHT: int = 232
    GAP: int = 6

    def __init__(self, parent: Any, on_pick: Callable[[int, str], Any]) -> None:
        """Build the empty table inside parent."""
        try:
            self.__m_ui: Any = TorchModuleHost().m_require("customtkinter")
            self.__m_on_pick: Callable[[int, str], Any] = on_pick
            self.m_frame: Any = self.__m_ui.CTkScrollableFrame(
                parent, height=self.HEIGHT, fg_color=T.PANEL, corner_radius=12, border_width=1,
                border_color=T.BORDER, scrollbar_button_color=T.BORDER,
            )
            self.__m_labels: list[tuple[Any, Any]] = []
            self.__m_cells: list[dict[str, ProgramCell]] = []
            self.__m_notes: dict[str, Any] = {}
            for place, title in enumerate(TrainingProgram.TITLES, 1):
                self.m_frame.grid_columnconfigure(place, weight=1, uniform="step")
                self.__m_text(title, 13, T.TEXT, True).grid(
                    row=0, column=place, sticky="w", padx=8, pady=(4, 0)
                )
                note = self.__m_text("", 11, T.CYAN)
                note.grid(row=1, column=place, sticky="w", padx=8, pady=(0, 4))
                self.__m_notes[TrainingProgram.COLUMNS[place - 1]] = note
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize ProgramTable: {exc}") from exc
        finally:
            pass

    def __m_text(self, text: str, size: int, colour: str, bold: bool = False) -> Any:
        """Return a label in the table."""
        try:
            return self.__m_ui.CTkLabel(
                self.m_frame, text=text, font=T.s_Font(size, bold), text_color=colour, height=16,
                anchor="w", justify="left",
            )
        except Exception:
            raise
        finally:
            pass

    def __m_fit(self, count: int) -> bool:
        """Have exactly so many rows."""
        try:
            while len(self.__m_cells) < count:
                place, line = len(self.__m_cells), 2 * len(self.__m_cells) + 2
                name, state = self.__m_text("", 13, T.TEXT, True), self.__m_text("", 11, T.MUTED)
                name.grid(row=line, column=0, sticky="sw", padx=(8, 12))
                state.grid(row=line + 1, column=0, sticky="nw", padx=(8, 12))
                self.__m_labels.append((name, state))
                cells = {}
                for number, column in enumerate(TrainingProgram.COLUMNS, 1):
                    cell = ProgramCell(self.m_frame, lambda column=column, place=place:
                                       self.__m_on_pick(place, column))
                    cell.m_frame.grid(row=line, rowspan=2, column=number, sticky="ew",
                                      padx=self.GAP // 2, pady=self.GAP // 2)
                    cells[column] = cell
                self.__m_cells.append(cells)
            while len(self.__m_cells) > count:
                for cell in self.__m_cells.pop().values():
                    cell.m_frame.destroy()
                for label in self.__m_labels.pop():
                    label.destroy()
            return True
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Now(
        program: TrainingProgram, rows: list[dict[str, dict[str, Any]]], place: int
    ) -> tuple[int, int, dict[str, dict[str, Any]]]:
        """Return which repetition of a row is shown (from 1), of how many, and its steps.

        That is the first one with something left to do, else the last.
        """
        try:
            numbers = [number for number, row in enumerate(program.m_places()) if row == place]
            for turn, number in enumerate(numbers, 1):
                steps = rows[number] if number < len(rows) else {}
                left = any(row["state"] != SpecialistRound.FINISHED for row in steps.values())
                if left or not steps or turn == len(numbers):
                    return turn, len(numbers), steps
            return 1, max(1, len(numbers)), {}
        except Exception as exc:
            raise ValueError(f"round {place + 1} cannot be shown: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_State(steps: dict[str, dict[str, Any]], turn: int, turns: int) -> str:
        """Return in words how a row stands."""
        try:
            states = {row["state"] for row in steps.values()}
            often = f"repeat {turns} times" if turns > 1 else ""
            if not states or states == {SpecialistRound.WAITING}:
                return often or "waits"
            word = "done" if states == {SpecialistRound.FINISHED} else (
                "training" if states & set(SpecialistRound.AT_WORK) else "begun"
            )
            return f"{word}, {turn} of {turns}" if turns > 1 else word
        except Exception:
            return ""
        finally:
            pass

    def m_show(
        self, program: TrainingProgram, rows: list[dict[str, dict[str, Any]]],
        picked: tuple[int, str],
    ) -> bool:
        """Show a program; rows are the steps of SpecialistRound when it is the one played."""
        try:
            self.__m_fit(len(program.m_rows))
            for column, note in self.__m_notes.items():
                plan = program.m_sounds.get(column)
                far = f"looks back {plan.m_lookback:g} ms" if plan and plan.m_lookback else (
                    "no lookback" if plan else "all four in one"
                    if column == TrainingProgram.JOINED else "goal: 30 % of the size"
                )
                note.configure(text=far, text_color=T.CYAN if plan else T.MUTED)
            for place, (steps, cells) in enumerate(
                zip(program.m_rows, self.__m_cells, strict=True)
            ):
                turn, turns, now = self.s_Now(program, rows, place)
                name, state = self.__m_labels[place]
                name.configure(text=f"Round {place + 1}",
                               text_color=T.ACCENT_LIGHT if place == picked[0] else T.TEXT)
                state.configure(text=self.s_State(now, turn, turns))
                for column, cell in cells.items():
                    cell.m_show(steps.get(column), now.get(column), (place, column) == picked)
            return True
        except Exception:
            return False
        finally:
            pass
