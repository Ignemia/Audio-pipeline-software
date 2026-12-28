"""The list of a run's generations (or of a GRU's checks), the latest on top."""

from collections.abc import Callable
from tkinter import ttk
from typing import Any

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.app_log import AppLog
from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.torch_module_host import TorchModuleHost


class GenerationTable:
    """New lines are only added, so the list keeps its place while a run goes on."""

    COLUMNS: tuple[tuple[str, str, int], ...] = (
        ("at", "Gen", 46), ("error", "Error", 50), ("size", "Neurons", 58), ("links", "Links", 48),
        ("batch", "Batch", 44), ("mark", "", 60),
    )
    MINE: str = "#fbbf24"

    def __init__(
        self, parent: Any, on_pick: Callable[[int], Any], hidden: tuple[str, ...] = ()
    ) -> None:
        """Build the list with its scrollbar, without the hidden columns; the owner places it."""
        try:
            ui: Any = TorchModuleHost().m_require("customtkinter")
            self.__m_on_pick: Callable[[int], Any] = on_pick
            self.__m_listed: tuple[str, int] = ("", 0)
            self.m_frame: Any = ui.CTkFrame(parent, fg_color="transparent")
            self.m_frame.grid_rowconfigure(0, weight=1)
            self.m_frame.grid_columnconfigure(0, weight=1)
            self.__m_table: Any = ttk.Treeview(
                self.m_frame, columns=[name for name, _, _ in self.COLUMNS], show="headings",
                style="Monitor.Treeview", selectmode="browse",
                displaycolumns=[name for name, _, _ in self.COLUMNS if name not in hidden],
            )
            for name, title, width in self.COLUMNS:
                self.__m_table.heading(name, text=title, anchor="w")
                self.__m_table.column(name, width=width, anchor="w", stretch=name == "mark")
            self.__m_table.tag_configure("front", foreground=T.SUCCESS)
            self.__m_table.tag_configure("mine", foreground=self.MINE)
            bar = ui.CTkScrollbar(self.m_frame, command=self.__m_table.yview)
            self.__m_table.configure(yscrollcommand=bar.set)
            self.__m_table.grid(row=0, column=0, sticky="nsew")
            bar.grid(row=0, column=1, sticky="ns")
            self.__m_table.bind("<<TreeviewSelect>>", self.__m_clicked)
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize GenerationTable: {exc}") from exc
        finally:
            pass

    def m_show(self, folder: str, records: list[dict[str, Any]]) -> bool:
        """Add new lines on top; a different run starts a new list."""
        try:
            known, listed = self.__m_listed
            table = self.__m_table
            if known != folder or listed > len(records):
                table.delete(*table.get_children())
                listed = 0
            for index in range(listed, len(records)):
                record = records[index]
                best = record.get("best_dev_loss", 0.0)
                before = records[index - 1].get("best_dev_loss") if index else None
                ahead = before is None or best < before
                mine, gradient = bool(record.get("hand_made")), "step" in record
                number = int(record["step"] if gradient else record["generation"])
                hidden = int(record.get("nodes", 0)) - N.OUTPUT_COUNT
                size = "" if gradient or hidden < 0 else f"{hidden}"
                links = f"{record['links']:,}" if "links" in record else ""
                mark = "yours" if mine else "new best" if ahead else ""
                mark = f"\u2665 {mark}" if record.get("liked") else mark
                table.insert(
                    "", 0, iid=str(index),
                    values=(f"{number:,}", f"{record.get('dev_loss', best):.3f}", size, links,
                            record.get("batch", ""), mark),
                    tags=("mine",) if mine else ("front",) if ahead else (),
                )
            steps = "step" in (records or [{}])[-1]
            for name, title, _ in self.COLUMNS:
                usual = title if not steps or name in ("error", "mark") else ""
                table.heading(name, text="Step" if steps and name == "at" else usual)
            self.__m_listed = (folder, len(records))
            return True
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_select(self, index: int) -> bool:
        """Mark a line and scroll to it."""
        try:
            if self.__m_table.selection() == (str(index),):
                return False
            self.__m_table.selection_set(str(index))
            self.__m_table.see(str(index))
            return True
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def __m_clicked(self, event: Any) -> bool:
        """A line was clicked."""
        try:
            del event
            chosen = self.__m_table.selection()
            return bool(chosen) and bool(self.__m_on_pick(int(chosen[0])))
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass
