"""Lines with a name and a value to type or to choose."""

from collections.abc import Callable
from typing import Any

from tools.app_log import AppLog
from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.torch_module_host import TorchModuleHost


class FieldSheet:
    """A typed value counts after Return or when the field is left. What cannot be used is said
    below the fields and put back.

    A field is (name, label, text, choices, note); without choices it is typed. A note is
    (words, colour) beside the value. With several columns the fields run down one after another.
    A field whose name begins with HEAD is a title; what stands below it stays in its column.
    """

    HEAD: str = "#"
    GAP: int = 2
    ABOVE: int = 10  # a title that is not the first in its column
    APART: int = 32  # between columns
    CELLS: int = 3  # name, note and value

    def __init__(self, parent: Any, on_change: Callable[[str, str], str], wide: int = 230,
                 columns: int = 1) -> None:
        """Build an empty sheet; on_change returns why a value is refused, or an empty text."""
        try:
            self.__m_ui: Any = TorchModuleHost().m_require("customtkinter")
            self.__m_on_change: Callable[[str, str], str] = on_change
            self.__m_wide: int = wide
            self.__m_columns: int = columns
            self.__m_plan: list[tuple[Any, ...]] = []
            self.__m_shown: dict[str, str] = {}
            self.__m_widgets: list[Any] = []
            self.__m_notes: dict[str, Any] = {}
            self.m_fields: dict[str, Any] = {}
            self.m_frame: Any = self.__m_ui.CTkFrame(parent, fg_color="transparent")
            for column in range(columns):
                self.m_frame.grid_columnconfigure(self.CELLS * column, weight=1, uniform="field")
            self.m_problem: Any = self.__m_ui.CTkLabel(
                self.m_frame, text="", font=T.s_Font(11), text_color=T.WARNING, anchor="w",
                justify="left", wraplength=wide + 80, height=16,
            )
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize FieldSheet: {exc}") from exc
        finally:
            pass

    def __m_place(self, fields: list[tuple[Any, ...]]) -> list[tuple[int, int]]:
        """Return the column and the line of every field, in as few lines as possible."""
        try:
            blocks: list[int] = []  # how many lines stay together
            titled = any(field[0].startswith(self.HEAD) for field in fields)
            for field in fields:
                if titled and blocks and not field[0].startswith(self.HEAD):
                    blocks[-1] += 1
                else:
                    blocks.append(1)
            for rows in range(max(blocks, default=1), len(fields) + 1):
                places, side, line = [], 0, 0
                for block in blocks:
                    if line + block > rows:
                        side, line = side + 1, 0
                    places += [(side, line + step) for step in range(block)]
                    line += block
                if side < self.__m_columns:
                    return places
            return [(0, line) for line in range(len(fields))]
        except Exception:
            raise
        finally:
            pass

    def __m_build(self, fields: list[tuple[Any, ...]]) -> bool:
        """Make one line per field."""
        try:
            for widget in self.__m_widgets:
                widget.destroy()
            self.__m_widgets, self.__m_notes, self.m_fields = [], {}, {}
            places = self.__m_place(fields)
            rows = max((line for _, line in places), default=0) + 1
            for (side, line), (name, label, _, choices, _) in zip(places, fields, strict=True):
                first, away = self.CELLS * side, self.APART if side else 0
                if name.startswith(self.HEAD):
                    title = self.__m_ui.CTkLabel(
                        self.m_frame, text=label, font=T.s_Font(13, True), anchor="w",
                        text_color=T.ACCENT_LIGHT)
                    title.grid(row=line, column=first, columnspan=self.CELLS, sticky="w",
                               padx=(away, 0), pady=(self.ABOVE if line else 0, self.GAP))
                    self.__m_widgets.append(title)
                    continue
                words = self.__m_ui.CTkLabel(
                    self.m_frame, text=label, font=T.s_Font(12), text_color=T.TEXT, anchor="w",
                    justify="left", wraplength=self.__m_wide,
                )
                words.grid(row=line, column=first, sticky="w", padx=(away, 8), pady=self.GAP)
                note = self.__m_ui.CTkLabel(self.m_frame, text="", font=T.s_Font(11), height=16)
                note.grid(row=line, column=first + 1, sticky="e", padx=(0, 8))
                field = self.__m_make(name, choices)
                field.grid(row=line, column=first + 2, sticky="e", pady=self.GAP)
                self.m_fields[name], self.__m_notes[name] = field, note
                self.__m_widgets += [words, note, field]
            self.m_problem.grid(row=rows, column=0, columnspan=self.CELLS * self.__m_columns,
                                sticky="ew")
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_make(self, name: str, choices: tuple[str, ...]) -> Any:
        """Return an entry or a menu."""
        try:
            if choices:
                return self.__m_ui.CTkOptionMenu(
                    self.m_frame, values=list(choices), width=128, height=28, fg_color=T.RAISED,
                    button_color=T.RAISED, button_hover_color=T.ACCENT, font=T.s_Font(12),
                    dropdown_fg_color=T.RAISED, command=lambda value: self.m_set(name, value),
                )
            entry = self.__m_ui.CTkEntry(
                self.m_frame, width=72, height=28, font=T.s_Font(12), fg_color=T.RAISED,
                border_color=T.BORDER, justify="center",
            )
            for event in ("<Return>", "<FocusOut>"):
                entry.bind(event, lambda _: self.m_set(name, entry.get()))
            return entry
        except Exception:
            raise
        finally:
            pass

    def __m_write(self, name: str, text: str) -> bool:
        """Put a text into a field."""
        try:
            field = self.m_fields[name]
            if hasattr(field, "delete"):
                field.delete(0, "end")
                field.insert(0, text)
            else:
                field.set(text)
            return True
        except Exception:
            raise
        finally:
            pass

    def m_show(self, fields: list[tuple[Any, ...]], anew: bool = False) -> bool:
        """Show the fields; what is typed and not finished stays, unless something else is shown."""
        try:
            plan = [(name, label, choices) for name, label, _, choices, _ in fields]
            if plan != self.__m_plan:
                self.__m_build(fields)
                self.__m_plan, anew = plan, True
            for name, _, text, _, note in fields:
                if name.startswith(self.HEAD):
                    continue
                if anew or self.__m_shown.get(name) != text:
                    self.__m_write(name, text)
                self.__m_notes[name].configure(text=note[0], text_color=note[1] or T.MUTED)
            self.__m_shown = {name: text for name, _, text, _, _ in fields}
            if anew:
                self.m_problem.configure(text="")
            return True
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_set(self, name: str, value: str) -> bool:
        """Take over a value from a field; False when it is the same or cannot be used."""
        try:
            before = self.__m_shown.get(name)
            if before is None or value == before:
                return False
            problem = self.__m_on_change(name, value)
            self.m_problem.configure(text=problem)
            if problem and name in self.m_fields:
                self.__m_write(name, before)
            return not problem
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass
