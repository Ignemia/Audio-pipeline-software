"""A list with columns in which one line can be picked."""

from collections.abc import Callable
from tkinter import ttk
from typing import Any

from tools.app_log import AppLog
from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.torch_module_host import TorchModuleHost


class PickList:
    """Lines are (key, texts, tone); a key that begins with HEAD is a heading, not a choice.

    What is picked stays picked while lines come and go.
    """

    HEAD: str = "#"
    TONES: dict[str, str] = {
        "good": T.SUCCESS, "busy": T.CYAN, "bad": T.WARNING, "quiet": T.MUTED, "head": T.DIM,
    }

    def __init__(
        self, parent: Any, columns: tuple[tuple[str, int], ...], on_pick: Callable[[str], Any],
        unpick: bool = False,
    ) -> None:
        """Build the list; columns are (title, width), the first one stretches."""
        try:
            ui: Any = TorchModuleHost().m_require("customtkinter")
            self.__m_on_pick: Callable[[str], Any] = on_pick
            self.__m_lines: list[tuple[str, tuple[str, ...], str]] = []
            self.__m_picked: str = ""
            self.m_frame: Any = ui.CTkFrame(parent, fg_color="transparent")
            self.m_frame.grid_rowconfigure(0, weight=1)
            self.m_frame.grid_columnconfigure(0, weight=1)
            names = [str(place) for place in range(len(columns))]
            self.m_table: Any = ttk.Treeview(
                self.m_frame, columns=names, show="headings", style="Monitor.Treeview",
                selectmode="browse",
            )
            for name, (title, width) in zip(names, columns, strict=True):
                self.m_table.heading(name, text=title, anchor="w")
                self.m_table.column(name, width=width, minwidth=width, anchor="w",
                                    stretch=name == "0")
            for tone, colour in self.TONES.items():
                self.m_table.tag_configure(tone, foreground=colour)
            bar = ui.CTkScrollbar(self.m_frame, command=self.m_table.yview)
            bar.grid(row=0, column=1, sticky="ns")
            bar.grid_remove()
            table: Any = self.m_table

            def Moved(first: str, last: str) -> None:
                """Show the bar only while the list is longer than its place."""
                (bar.grid_remove if float(last) - float(first) >= 1.0 else bar.grid)()
                bar.set(first, last)  # last: drawing can call this again with newer numbers

            table.configure(yscrollcommand=Moved)
            self.m_table.grid(row=0, column=0, sticky="nsew")
            self.m_table.bind("<<TreeviewSelect>>", self.__m_clicked)
            if unpick:  # a click on the picked line closes it; on_pick gets ""
                self.m_table.bind("<Button-1>", self.__m_again)
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize PickList: {exc}") from exc
        finally:
            pass

    def m_show(self, lines: list[tuple[str, tuple[str, ...], str]], picked: str = "") -> bool:
        """Show the lines and mark the picked one."""
        try:
            table = self.m_table
            if [line[0] for line in lines] != [line[0] for line in self.__m_lines]:
                place = table.yview()[0] if self.__m_lines else 0.0
                table.delete(*table.get_children())
                for key, texts, tone in lines:
                    table.insert("", "end", iid=key, values=texts, tags=(tone,))
                table.yview_moveto(place)
            else:
                for line, before in zip(lines, self.__m_lines, strict=True):
                    if line != before:
                        table.item(line[0], values=line[1], tags=(line[2],))
            self.__m_lines, self.__m_picked = list(lines), picked
            wanted = (picked,) if picked and table.exists(picked) else ()
            if tuple(table.selection()) != wanted:
                table.selection_set(wanted)
            return True
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def __m_again(self, event: Any) -> str | None:
        """A button went down on the list."""
        try:
            if not self.__m_picked or self.m_table.identify_row(event.y) != self.__m_picked:
                return None
            self.__m_picked = ""
            self.m_table.selection_set(())
            self.__m_on_pick("")
            return "break"
        except Exception:
            return None
        finally:
            pass

    def __m_clicked(self, _: Any) -> bool:
        """A line was clicked."""
        try:
            chosen = self.m_table.selection()
            if not chosen or chosen[0] == self.__m_picked:
                return False
            if chosen[0].startswith(self.HEAD):
                self.m_table.selection_set((self.__m_picked,) if self.__m_picked else ())
                return False
            self.__m_picked = chosen[0]
            self.__m_on_pick(chosen[0])
            return True
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass
