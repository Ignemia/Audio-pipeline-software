"""The generations of a run with a picked network: its result, its parents and its children."""

import threading
from collections.abc import Callable
from pathlib import Path
from typing import Any

from tools.app_log import AppLog
from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.population_chart import PopulationChart
from tools.vad_training.population_history import PopulationHistory
from tools.vad_training.population_importer import PopulationImporter
from tools.vad_training.torch_module_host import TorchModuleHost


class PopulationView:
    """The owner draws the picked network: on_pick(network or None, title, facts)."""

    HELP: str = (
        "Each dot is a network \u00b7 lower is better \u00b7 yellow: yours \u00b7 green: liked "
        "\u00b7 click one: blue leads to its ancestors, orange to its descendants"
    )
    OLD: str = "This run kept only its winners and, for NEAT, the survivors every 10 generations."
    HEIGHT: int = 260
    GONE: str = "This network was not kept: it had no children\nand was not among the best."

    def __init__(
        self, parent: Any, scale: float, on_pick: Callable[[Any, str, str], Any],
        height: int = HEIGHT,
    ) -> None:
        """Build the chart with its switch; the owner places m_frame."""
        try:
            ui: Any = TorchModuleHost().m_require("customtkinter")
            self.__m_on_pick: Callable[[Any, str, str], Any] = on_pick
            self.__m_history: PopulationHistory | None = None
            self.__m_folder: str = ""
            self.__m_name: str = ""
            self.__m_loader: threading.Thread | None = None
            self.__m_row: int = -1
            self.m_frame: Any = ui.CTkFrame(parent, fg_color="transparent")
            self.m_frame.grid_columnconfigure(0, weight=1)
            self.__m_note: Any = ui.CTkLabel(
                self.m_frame, text=self.HELP, font=T.s_Font(11), text_color=T.MUTED, anchor="w",
                justify="left", wraplength=440,
            )
            self.__m_note.grid(row=0, column=0, sticky="ew", padx=(16, 8), pady=(6, 0))
            self.m_only_mine: Any = ui.CTkSwitch(
                self.m_frame, text="Only mine", font=T.s_Font(12), text_color=T.TEXT,
                progress_color=T.ACCENT, switch_height=16, switch_width=32, command=self.m_draw,
            )
            self.m_only_mine.grid(row=0, column=1, sticky="e", padx=(0, 14), pady=(6, 0))
            self.m_chart: PopulationChart = PopulationChart(self.m_frame, scale, height)
            self.m_chart.m_widget.grid(row=1, column=0, columnspan=2, sticky="ew", padx=8)
            self.m_chart.m_on_pick = self.m_pick
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize PopulationView: {exc}") from exc
        finally:
            pass

    def m_show(
        self, row: dict[str, Any], records: list[dict[str, Any]], again: bool = False
    ) -> bool:
        """Follow a run; the files of an older one are read in the background first.

        again: tell the owner about the picked network even when nothing is new.
        """
        try:
            if row["folder"] != self.__m_folder:
                self.__m_folder, self.__m_name = row["folder"], row["name"]
                self.__m_history, self.__m_row = PopulationHistory(Path(row["folder"])), -1
                self.__m_load(row, records)
            if self.__m_loader is not None and self.__m_loader.is_alive():
                self.__m_on_pick(None, f"{self.__m_name} \u00b7 population", "")
                return self.m_chart.m_show({}, message="Reading the generations\u2026")
            self.__m_loader = None
            history = self.__m_history
            fresh = history is not None and history.m_update()
            if history is not None and self.__m_row < 0 and history.m_best() >= 0:
                return self.m_pick(history.m_best())
            if history is None or history.m_best() < 0:
                self.__m_on_pick(None, f"{self.__m_name} \u00b7 population", "")
                return self.m_chart.m_show({}, message="No generation was kept yet")
            return self.m_pick(self.__m_row) if fresh or again else True
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def __m_load(self, row: dict[str, Any], records: list[dict[str, Any]]) -> bool:
        """Put the log of an ended older run together, once."""
        try:
            old = row["state"] not in ("running", "paused", "waiting") and bool(records)
            if old:
                importer = PopulationImporter(Path(row["folder"]))
                self.__m_loader = threading.Thread(
                    target=importer.m_import, args=(list(records),), daemon=True
                )
                self.__m_loader.start()
                self.__m_loader.join(0.2)  # a run with a log needs nothing: show it at once
            return old
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_draw(self) -> bool:
        """Draw the dots and the family of the picked network."""
        try:
            history = self.__m_history
            if history is None:
                return False
            partial = PopulationImporter.s_IsImported(Path(self.__m_folder))
            self.__m_note.configure(text=f"{self.HELP}\n{self.OLD}" if partial else self.HELP)
            family = history.m_family(self.__m_row) if self.__m_row >= 0 else ([], [])
            return self.m_chart.m_show(
                history.m_rows, self.__m_row, family, bool(self.m_only_mine.get()),
                "No network is yours",
            )
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_pick(self, row: int) -> bool:
        """Show the network of a dot."""
        try:
            history = self.__m_history
            if history is None:
                return False
            self.__m_row = row
            self.m_draw()
            facts = history.m_describe(row, history.m_family(row))
            time, key = (int(history.m_rows[name][row]) for name in ("generation", "key"))
            title = f"{self.__m_name} \u00b7 generation {time:,}, network {key:,}"
            self.__m_on_pick(history.m_network(row), title, facts)
            return True
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_size(self) -> dict[str, Any]:
        """Return the size of the picked network, also of one that was not kept."""
        try:
            if self.__m_history is None or self.__m_row < 0:
                return {}
            return {name: int(self.__m_history.m_rows[name][self.__m_row])
                    for name in ("neurons", "links")}
        except (IndexError, KeyError):
            return {}
        finally:
            pass

    def m_get_origin(self) -> str:
        """Return a short text about where the picked network was seen."""
        try:
            if self.__m_history is None or self.__m_row < 0:
                return ""
            time, key = (int(self.__m_history.m_rows[name][self.__m_row])
                         for name in ("generation", "key"))
            return f"network {key:,} from generation {time:,} of {self.__m_name}"
        except (IndexError, KeyError):
            return ""
        finally:
            pass
