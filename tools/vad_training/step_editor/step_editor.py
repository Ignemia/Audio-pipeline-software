"""The values of the picked step, of its round and of its sound."""

from collections.abc import Callable
from dataclasses import replace
from typing import Any

from tools.vad_training.enums import TrainingMethod
from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.program_step import ProgramStep
from tools.vad_training.torch_module_host import TorchModuleHost
from tools.vad_training.training_program import TrainingProgram


class StepEditor:
    """A typed value counts after Return or when the field is left. What cannot be used is said
    and put back.
    """

    WIDTH: int = 330
    BEST: str = "best so far"
    FRESH: str = "new networks"
    # name, label, and what it holds for
    FIELDS: tuple[tuple[str, str, str], ...] = (
        ("minutes", "Minutes", "step"),
        ("until", "Ends early at ... % right (0: no)", "step"),
        ("place", "Order in this round", "step"),
        ("repeat", "Repeat this round ... times", "round"),
        ("lookback", "Looks back ... ms (0: off)", "sound"),
        ("apart", "Tells voices apart after ... ms", "sound"),
        ("own", "Recognising its sound counts ... %", "sound"),
        ("others", "Refusing other voices counts ... %", "sound"),
        ("sure", "A voice always opens from ... % on", "whole"),
    )
    HINTS: dict[str, str] = {
        "sound": "In every round. Refusing noise counts the rest: the noise network helps there.",
        "whole": "Below that, a sure noise network keeps the gate closed.",
    }

    def __init__(
        self, parent: Any, on_change: Callable[[TrainingProgram], str],
        on_remove: Callable[[], Any],
    ) -> None:
        """Build the fields; on_change gets a changed copy and returns why it is refused, or ""."""
        try:
            self.__m_ui: Any = TorchModuleHost().m_require("customtkinter")
            ui = self.__m_ui
            self.__m_on_change: Callable[[TrainingProgram], str] = on_change
            self.__m_program: TrainingProgram = TrainingProgram()
            self.__m_picked: tuple[int, str] = (0, TrainingProgram.COLUMNS[0])
            self.__m_shown: dict[str, str] = {}
            self.m_frame: Any = ui.CTkScrollableFrame(
                parent, width=self.WIDTH, fg_color=T.PANEL, corner_radius=12, border_width=1,
                border_color=T.BORDER, scrollbar_button_color=T.BORDER,
            )
            self.m_frame.grid_columnconfigure(0, weight=1)
            self.__m_title: Any = ui.CTkLabel(
                self.m_frame, text="", font=T.s_Font(16, True), text_color=T.TEXT, anchor="w"
            )
            self.__m_title.grid(row=0, column=0, columnspan=2, sticky="ew", padx=10, pady=(6, 4))
            self.__m_menus: dict[str, Any] = {}
            self.__m_entries: dict[str, Any] = {}
            self.__m_lines: dict[str, list[tuple[Any, dict[str, Any]]]] = {
                group: [] for group in ("step", "method", "fresh", "round", "sound", "whole")
            }
            line = self.__m_menu(1, "method", "Method")
            line = self.__m_menu(line, "fresh", "Starts from", (self.BEST, self.FRESH))
            before = "step"
            for name, label, group in self.FIELDS:
                if group != before:
                    line, before = self.__m_head(line, group), group
                line = self.__m_entry(line, name, label, group)
            self.__m_remove: Any = ui.CTkButton(
                self.m_frame, text="Remove this step", command=on_remove, height=28,
                fg_color=T.RAISED, hover_color=T.BORDER, font=T.s_Font(12), text_color=T.TEXT,
            )
            self.__m_place(self.__m_remove, "step", row=line, column=0, columnspan=2,
                           sticky="w", padx=10, pady=(12, 8))
            self.__m_note: Any = ui.CTkLabel(
                self.m_frame, text="", font=T.s_Font(11), text_color=T.WARNING, anchor="w",
                justify="left", wraplength=self.WIDTH - 40,
            )
            self.__m_note.grid(row=line + 1, column=0, columnspan=2, sticky="ew", padx=10)
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize StepEditor: {exc}") from exc
        finally:
            pass

    def __m_place(self, widget: Any, group: str, **grid: Any) -> bool:
        """Put a widget in its place and remember to which group it belongs."""
        try:
            widget.grid(**grid)
            self.__m_lines[group].append((widget, grid))
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_label(self, line: int, text: str, group: str) -> bool:
        """The words in front of a field."""
        try:
            label = self.__m_ui.CTkLabel(
                self.m_frame, text=text, font=T.s_Font(12), text_color=T.TEXT, anchor="w"
            )
            return self.__m_place(label, group, row=line, column=0, sticky="w", padx=(10, 6))
        except Exception:
            raise
        finally:
            pass

    def __m_head(self, line: int, group: str) -> int:
        """The hint above a group of fields; returns the next line."""
        try:
            hint = self.HINTS.get(group, "")
            label = self.__m_ui.CTkLabel(
                self.m_frame, text=hint, font=T.s_Font(11), text_color=T.MUTED, anchor="w",
                justify="left", wraplength=self.WIDTH - 40, height=6 if not hint else 28,
            )
            self.__m_place(label, group, row=line, column=0, columnspan=2, sticky="ew", padx=10,
                           pady=(8, 2))
            return line + 1
        except Exception:
            raise
        finally:
            pass

    def __m_menu(self, line: int, name: str, text: str, values: tuple[str, ...] = ()) -> int:
        """A choice; returns the next line."""
        try:
            self.__m_label(line, text, name)
            menu = self.__m_ui.CTkOptionMenu(
                self.m_frame, values=list(values), width=128, height=28, fg_color=T.RAISED,
                button_color=T.RAISED, button_hover_color=T.ACCENT, font=T.s_Font(12),
                dropdown_fg_color=T.RAISED, command=lambda value: self.m_set(name, value),
            )
            self.__m_menus[name] = menu
            self.__m_place(menu, name, row=line, column=1, sticky="e", padx=(4, 10), pady=2)
            return line + 1
        except Exception:
            raise
        finally:
            pass

    def __m_entry(self, line: int, name: str, text: str, group: str) -> int:
        """A field for a number; returns the next line."""
        try:
            self.__m_label(line, text, group)
            entry = self.__m_ui.CTkEntry(
                self.m_frame, width=64, height=28, font=T.s_Font(12), fg_color=T.RAISED,
                border_color=T.BORDER, justify="center",
            )
            for event in ("<Return>", "<FocusOut>"):
                entry.bind(event, lambda _: self.m_set(name, entry.get()))
            self.__m_entries[name] = entry
            self.__m_place(entry, group, row=line, column=1, sticky="e", padx=(4, 10), pady=2)
            return line + 1
        except Exception:
            raise
        finally:
            pass

    def __m_values(self) -> dict[str, str]:
        """Return the text of every field for the picked step."""
        try:
            place, column = self.__m_picked
            program, values = self.__m_program, {"sure": f"{100.0 * self.__m_program.m_sure:g}"}
            if place < len(program.m_rows):
                values["repeat"] = str(program.m_repeats[place])
                step = program.m_rows[place].get(column)
                if step is not None:
                    values.update(
                        method=T.METHODS[step.m_method.value][0], minutes=f"{step.m_minutes:g}",
                        fresh=self.FRESH if step.m_fresh else self.BEST,
                        until=f"{step.m_until:g}", place=str(step.m_place),
                    )
            plan = program.m_sounds.get(column)
            if plan is not None:
                values.update(
                    lookback=f"{plan.m_lookback:g}", apart=f"{plan.m_apart:g}",
                    own=f"{100.0 * plan.m_own:g}", others=f"{100.0 * plan.m_others:g}",
                )
            return values
        except Exception:
            raise
        finally:
            pass

    def m_show(self, program: TrainingProgram, picked: tuple[int, str]) -> bool:
        """Show a step; fields that were typed in and not finished stay as they are."""
        try:
            moved = picked != self.__m_picked or program is not self.__m_program
            self.__m_program, self.__m_picked = program, picked
            place, column = picked
            title = TrainingProgram.TITLES[TrainingProgram.COLUMNS.index(column)]
            self.__m_title.configure(text=f"Round {place + 1} \u00b7 {title}")
            values, sound = self.__m_values(), column in TrainingProgram.SOUNDS
            groups = {"step": "minutes" in values, "round": "repeat" in values, "sound": sound,
                      "whole": True, "method": "method" in values,
                      "fresh": "method" in values and sound}
            for group, widgets in self.__m_lines.items():
                for widget, grid in widgets:
                    if groups[group]:
                        widget.grid(**grid)
                    else:
                        widget.grid_remove()
            self.__m_menus["method"].configure(values=[
                T.METHODS[method.value][0] for method in TrainingProgram.METHODS[column]
            ])
            for name, text in values.items():
                if not moved and self.__m_shown.get(name) == text:
                    continue
                if name in self.__m_menus:
                    self.__m_menus[name].set(text)
                else:
                    self.__m_write(name, text)
            self.__m_shown = values
            if moved:
                self.__m_note.configure(text="")
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_write(self, name: str, text: str) -> bool:
        """Put a text into a field."""
        try:
            entry = self.__m_entries[name]
            entry.delete(0, "end")
            entry.insert(0, text)
            return True
        except Exception:
            raise
        finally:
            pass

    def m_changed(self, name: str, value: str) -> TrainingProgram:
        """Return a copy of the program with one other value; raises ValueError saying why not."""
        try:
            made = TrainingProgram.s_FromDict(self.__m_program.m_to_dict())
            place, column = self.__m_picked
            step = made.m_rows[place].get(column, ProgramStep())
            if name == "method":
                method = next(key for key, shown in T.METHODS.items() if shown[0] == value)
                step = replace(step, m_method=TrainingMethod(method))
            elif name == "fresh":
                step = replace(step, m_fresh=value == self.FRESH)
            else:
                try:
                    number = float(value.strip().replace(",", ".").rstrip("%"))
                except ValueError as exc:
                    raise ValueError(f"'{value}' is not a number") from exc
                if name in ("place", "repeat") and number != int(number):
                    raise ValueError(f"'{value}' is not a whole number")
                if name == "repeat":
                    if not 1 <= number <= TrainingProgram.ROUNDS_MOST:
                        raise ValueError(f"Repeat: from 1 to {TrainingProgram.ROUNDS_MOST} times")
                    made.m_repeats[place] = int(number)
                elif name == "sure":
                    if not 50.0 <= number <= 99.0:
                        raise ValueError("A voice always opens: must be from 50 to 99 %")
                    made.m_sure = number / 100.0
                elif name in ("lookback", "apart", "own", "others"):
                    share = number / 100.0 if name in ("own", "others") else number
                    change: dict[str, Any] = {f"m_{name}": share}
                    plan = made.m_sounds[column]
                    if name == "own":  # noise keeps its part when it can
                        change["m_others"] = min(plan.m_others, round(1.0 - share, 6))
                    made.m_sounds[column] = replace(plan, **change)
                else:
                    change = {f"m_{name}": int(number) if name == "place" else number}
                    step = replace(step, **change)
            if column in made.m_rows[place]:
                made.m_rows[place][column] = step
            return made
        except (KeyError, IndexError, StopIteration) as exc:
            raise ValueError(f"this cannot be changed here: {exc}") from exc
        finally:
            pass

    def m_set(self, name: str, value: str) -> bool:
        """Take over a value from a field; False when it is the same or cannot be used."""
        try:
            before = self.__m_shown.get(name)
            if before is None or value == before:
                return False
            try:
                problem = self.__m_on_change(self.m_changed(name, value))
            except ValueError as exc:
                problem = str(exc)
            self.__m_note.configure(text=problem)
            if problem:
                if name in self.__m_menus:
                    self.__m_menus[name].set(before)
                else:
                    self.__m_write(name, before)
            return not problem
        except Exception:
            return False
        finally:
            pass
