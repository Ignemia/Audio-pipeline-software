"""The table of a training program: stages down, networks across."""

from collections.abc import Callable
from typing import Any

from tools.app_log import AppLog
from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.program_cell import ProgramCell
from tools.vad_training.specialist_round import SpecialistRound
from tools.vad_training.torch_module_host import TorchModuleHost
from tools.vad_training.training_program import TrainingProgram


class ProgramTable:
    """Clicking a cell picks its step, clicking a + adds one. It scrolls only when a program has
    more stages than the window has room for.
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
            self.m_frame.grid_columnconfigure(len(TrainingProgram.TITLES) + 1, minsize=self.GAP)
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
    def s_State(steps: dict[str, dict[str, Any]]) -> tuple[str, str]:
        """Return in a word how a stage stands, and its colour."""
        try:
            states = {row["state"] for row in steps.values()}
            if not states or states == {SpecialistRound.WAITING}:
                return "waits", T.MUTED
            if states == {SpecialistRound.FINISHED}:
                return "done", T.SUCCESS
            busy = states & set(SpecialistRound.AT_WORK)
            return ("training", T.CYAN) if busy else ("begun", T.WARNING)
        except KeyError:
            return "", T.MUTED
        finally:
            pass

    def m_show(
        self, program: TrainingProgram, rows: list[dict[str, dict[str, Any]]],
        picked: tuple[int, str],
    ) -> bool:
        """Show a program; rows are the steps of SpecialistRound when it is the one played."""
        try:
            self.__m_fit(len(program.m_rows))
            bar, view = self.m_frame._scrollbar, self.m_frame._parent_canvas
            (bar.grid_remove if view.yview() == (0.0, 1.0) else bar.grid)()
            for column, note in self.__m_notes.items():
                plan = program.m_sounds.get(column)
                far = f"looks back {plan.m_lookback:g} ms" if plan and plan.m_lookback else (
                    "no lookback" if plan else "all four in one"
                    if column == TrainingProgram.JOINED else "the joined one, shrunk"
                )
                note.configure(text=far, text_color=T.CYAN if plan else T.MUTED)
            for place, (steps, cells) in enumerate(
                zip(program.m_rows, self.__m_cells, strict=True)
            ):
                now = rows[place] if place < len(rows) else {}
                name, state = self.__m_labels[place]
                name.configure(text=f"Stage {place + 1}",
                               text_color=T.ACCENT_LIGHT if place == picked[0] else T.TEXT)
                word, colour = self.s_State(now)
                state.configure(text=word, text_color=colour)
                for column, cell in cells.items():
                    cell.m_show(steps.get(column), now.get(column), (place, column) == picked)
            return True
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass
