"""One method's tab: its runs, the chosen network, the curve and every generation."""

from collections.abc import Callable
from pathlib import Path
from tkinter import ttk
from typing import Any

from tools.vad_training.evolution_overview_tab.utils import Overview_Layer_Search
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.evolution_run_store import EvolutionRunStore
from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.network_canvas import NetworkCanvas
from tools.vad_training.network_canvas.utils import (
    Network_From_Genome,
    Network_From_Model,
    Network_Trim,
)
from tools.vad_training.run_card import RunCard
from tools.vad_training.score_chart import ScoreChart
from tools.vad_training.settings_panel import SettingsPanel
from tools.vad_training.torch_module_host import TorchModuleHost
from tools.vad_training.training_rating import TrainingRating
from tools.vad_training.window_memory import WindowMemory


class EvolutionOverviewTab:
    """Front runner: best so far on fixed scenes. Winner: best of one generation's own scenes."""

    FRONT: str = "Front runner"
    WINNER: str = "Generation winner"
    RESULTS: str = "Results"
    SETTINGS: str = "Training settings"

    def __init__(
        self, parent: Any, store: EvolutionRunStore, name: str, scale: float,
        on_edit: Callable[[dict[str, Any], int], Any], on_start: Callable[[dict[str, Any]], Any],
        on_message: Callable[[str], Any], memory: WindowMemory,
    ) -> None:
        """Build the page for one phase of the plan."""
        try:
            self.__m_ui: Any = TorchModuleHost().m_require("customtkinter")
            self.__m_store: EvolutionRunStore = store
            self.m_name: str = name
            self.__m_on_edit: Callable[[dict[str, Any], int], Any] = on_edit
            self.__m_on_start: Callable[[dict[str, Any]], Any] = on_start
            self.__m_picked: str = ""
            self.__m_row: dict[str, Any] | None = None
            self.__m_records: list[dict[str, Any]] = []
            self.__m_generation: int = -1
            self.__m_drawn: Any = None
            self.__m_listed: tuple[str, int] = ("", 0)
            self.__m_cards: list[RunCard] = []
            self.__m_rows: list[dict[str, Any]] = []
            self.m_frame: Any = self.__m_ui.CTkFrame(parent, fg_color="transparent")
            self.m_frame.grid_columnconfigure(1, weight=1)
            self.m_frame.grid_rowconfigure(0, weight=1)
            self.__m_side: Any = self.__m_ui.CTkScrollableFrame(
                self.m_frame, width=250, fg_color="transparent", scrollbar_button_color=T.APP
            )
            self.__m_side.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
            self.__m_side.grid_columnconfigure(0, weight=1)
            self.__m_build_middle(scale)
            self.__m_build_right(on_message, memory)
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize EvolutionOverviewTab: {exc}") from exc
        finally:
            pass

    def __m_panel(self) -> Any:
        """Create a rounded panel."""
        try:
            return self.__m_ui.CTkFrame(
                self.m_frame, fg_color=T.PANEL, corner_radius=12, border_width=1,
                border_color=T.BORDER,
            )
        except Exception:
            raise
        finally:
            pass

    def __m_build_middle(self, scale: float) -> bool:
        """Network above, curve below."""
        try:
            panel = self.__m_panel()
            panel.grid(row=0, column=1, sticky="nsew")
            panel.grid_columnconfigure(0, weight=1)
            panel.grid_rowconfigure(1, weight=1)
            head = self.__m_ui.CTkFrame(panel, fg_color="transparent")
            head.grid(row=0, column=0, sticky="ew", padx=16, pady=(12, 8))
            head.grid_columnconfigure(0, weight=1)
            self.__m_title: Any = self.__m_ui.CTkLabel(
                head, text="", font=T.s_Font(16, True), text_color=T.TEXT, anchor="w"
            )
            self.__m_title.grid(row=0, column=0, sticky="w")
            self.__m_view: Any = self.__m_ui.CTkSegmentedButton(
                head, values=[self.FRONT, self.WINNER], command=self.__m_switch,
                font=T.s_Font(12), fg_color=T.RAISED, selected_color=T.ACCENT,
                selected_hover_color=T.ACCENT_LIGHT, unselected_color=T.RAISED,
            )
            self.__m_view.set(self.FRONT)
            self.__m_view.grid(row=0, column=1, sticky="e")
            self.__m_network: NetworkCanvas = NetworkCanvas(panel, scale)
            self.__m_network.m_widget.grid(row=1, column=0, sticky="nsew", padx=2)
            self.__m_ui.CTkLabel(
                panel, text="Error on the development scenes \u00b7 lower is better \u00b7 "
                "stripes: batches with their own scenes \u00b7 click to look at a generation",
                font=T.s_Font(11), text_color=T.MUTED, anchor="w",
            ).grid(row=2, column=0, sticky="ew", padx=16, pady=(8, 0))
            self.__m_chart: ScoreChart = ScoreChart(panel, scale)
            self.__m_chart.m_widget.grid(row=3, column=0, sticky="ew", padx=8, pady=(0, 8))
            self.__m_chart.m_on_pick = self.m_pick_record
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_build_right(
        self, on_message: Callable[[str], Any], memory: WindowMemory
    ) -> bool:
        """Controls; below them the results or the training settings."""
        try:
            panel = self.__m_panel()
            panel.grid(row=0, column=2, sticky="nsew", padx=(12, 0))
            panel.grid_rowconfigure(4, weight=1)
            panel.grid_columnconfigure((0, 1), weight=1, uniform="b")
            look = {"height": 34, "corner_radius": 8, "font": T.s_Font(13)}
            self.__m_main: Any = self.__m_ui.CTkButton(
                panel, text="Start", command=self.__m_press_main, fg_color=T.ACCENT,
                hover_color=T.ACCENT_LIGHT, **look,
            )
            self.__m_stop: Any = self.__m_ui.CTkButton(
                panel, text="Stop", command=self.__m_press_stop, fg_color=T.RAISED,
                hover_color=T.BORDER, **look,
            )
            self.__m_edit: Any = self.__m_ui.CTkButton(
                panel, text="Modify network", command=self.__m_press_edit, fg_color="transparent",
                border_width=1, border_color=T.ACCENT, hover_color=T.RAISED, **look,
            )
            self.__m_main.grid(row=0, column=0, sticky="ew", padx=(14, 5), pady=(14, 8))
            self.__m_stop.grid(row=0, column=1, sticky="ew", padx=(5, 14), pady=(14, 8))
            self.__m_edit.grid(row=1, column=0, columnspan=2, sticky="ew", padx=14)
            self.__m_facts: Any = self.__m_ui.CTkLabel(
                panel, text="", justify="left", font=T.s_Font(12), text_color=T.MUTED,
                anchor="w", wraplength=270,
            )
            self.__m_side_view: Any = self.__m_ui.CTkSegmentedButton(
                panel, values=[self.RESULTS, self.SETTINGS], command=self.__m_switch_side,
                font=T.s_Font(12), fg_color=T.RAISED, selected_color=T.ACCENT,
                selected_hover_color=T.ACCENT_LIGHT, unselected_color=T.RAISED,
            )
            self.__m_side_view.set(self.RESULTS)
            self.__m_side_view.grid(
                row=2, column=0, columnspan=2, sticky="ew", padx=14, pady=(10, 0)
            )
            self.__m_facts.grid(row=3, column=0, columnspan=2, sticky="ew", padx=16, pady=10)
            self.__m_settings: SettingsPanel = SettingsPanel(
                panel, self.__m_store.m_root, on_message, memory
            )
            holder = self.__m_ui.CTkFrame(panel, fg_color="transparent")
            holder.grid(row=4, column=0, columnspan=2, sticky="nsew", padx=(14, 6), pady=(0, 12))
            self.__m_holder: Any = holder
            holder.grid_rowconfigure(0, weight=1)
            holder.grid_columnconfigure(0, weight=1)
            columns = (("at", "Gen", 52), ("error", "Error", 54), ("size", "Neurons", 60),
                       ("batch", "Batch", 50), ("mark", "", 66))
            self.__m_table: Any = ttk.Treeview(
                holder, columns=[name for name, _, _ in columns], show="headings",
                style="Monitor.Treeview", selectmode="browse",
            )
            for name, title, width in columns:
                self.__m_table.heading(name, text=title, anchor="w")
                self.__m_table.column(name, width=width, anchor="w", stretch=name == "mark")
            self.__m_table.tag_configure("front", foreground=T.SUCCESS)
            self.__m_table.tag_configure("mine", foreground="#fbbf24")
            bar = self.__m_ui.CTkScrollbar(holder, command=self.__m_table.yview)
            self.__m_table.configure(yscrollcommand=bar.set)
            self.__m_table.grid(row=0, column=0, sticky="nsew")
            bar.grid(row=0, column=1, sticky="ns")
            self.__m_table.bind("<<TreeviewSelect>>", self.__m_table_picked)
            return True
        except Exception:
            raise
        finally:
            pass

    def m_refresh(self, rows: list[dict[str, Any]]) -> bool:
        """Show the runs of this phase as they are now."""
        try:
            self.__m_rows = rows
            while len(self.__m_cards) < len(rows):
                index = len(self.__m_cards)
                card = RunCard(self.__m_side, lambda number=index: self.m_pick_run(number))
                card.m_frame.grid(row=index, column=0, sticky="ew", pady=(0, 8))
                self.__m_cards.append(card)
            shown = next((row for row in rows if row["folder"] == self.__m_picked), None)
            if shown is None:
                lively = [row for row in rows if row["state"] in ("running", "paused")]
                known = [row for row in rows if row["auc"] is not None]
                shown = max(
                    lively or known or rows,
                    key=lambda row: row["rating"] or row["auc"] or 0.0, default=None,
                )
            self.__m_row = shown
            for card, row in zip(self.__m_cards, rows, strict=False):
                card.m_show(row, row is shown)
                card.m_frame.grid()
            for card in self.__m_cards[len(rows) :]:
                card.m_frame.grid_remove()
            if shown is None:
                return False
            self.__m_records = self.__m_store.m_read_history(Path(shown["folder"]))
            self.__m_update_buttons(shown)
            self.__m_update_table(shown)
            self.__m_settings.m_refresh(shown)
            self.__m_chart.m_show(self.__m_records, self.__m_generation)
            return self.__m_update_network(shown)
        except Exception:
            return False
        finally:
            pass

    def __m_update_buttons(self, row: dict[str, Any]) -> bool:
        """Name the main button after what it will do."""
        try:
            state = row["state"]
            names = {"running": "Pause", "paused": "Resume", "waiting": "Start",
                     "stopped": "Continue", "interrupted": "Continue", "failed": "Try again"}
            legacy = state in ("running", "paused") and not row["status"]
            usable = state in names and "kind" in row["spec"] and not legacy
            self.__m_main.configure(
                text=names.get(state, "Finished"), state="normal" if usable else "disabled",
                fg_color=T.ACCENT if usable else T.RAISED,
            )
            live = state in ("running", "paused") and not legacy
            self.__m_stop.configure(state="normal" if live else "disabled")
            method = row["spec"].get("kind") or row["spec"].get("method", "neat")
            neat = method == "neat"
            editable = neat and row["auc"] is not None
            self.__m_edit.configure(state="normal" if editable else "disabled")
            for widget in (self.__m_edit, self.__m_view):
                if neat:
                    widget.grid()
                else:
                    widget.grid_remove()
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_update_table(self, row: dict[str, Any]) -> bool:
        """Add new generations on top; a different run starts a new list."""
        try:
            folder, listed = self.__m_listed
            table = self.__m_table
            if folder != row["folder"] or listed > len(self.__m_records):
                table.delete(*table.get_children())
                listed = 0
            for index in range(listed, len(self.__m_records)):
                record = self.__m_records[index]
                best = record.get("best_dev_loss", 0.0)
                before = self.__m_records[index - 1].get("best_dev_loss") if index else None
                ahead = before is None or best < before
                mine = bool(record.get("hand_made"))
                gradient = "step" in record
                number = int(record["step"] if gradient else record["generation"])
                size = "" if gradient else f"{int(record.get('nodes', 0))}"
                mark = "yours" if mine else "new best" if ahead else ""
                table.insert(
                    "", 0, iid=str(index),
                    values=(f"{number:,}", f"{record.get('dev_loss', best):.3f}", size,
                            record.get("batch", ""), mark),
                    tags=("mine",) if mine else ("front",) if ahead else (),
                )
            if "step" in (self.__m_records or [{}])[-1]:
                table.heading("at", text="Step")
                table.heading("size", text="")
                table.heading("batch", text="")
            self.__m_listed = (row["folder"], len(self.__m_records))
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_update_network(self, row: dict[str, Any]) -> bool:
        """Draw the front runner or the picked generation's winner."""
        try:
            winner = self.__m_view.get() == self.WINNER and self.__m_generation >= 0
            folder = Path(row["folder"])
            mark = (row["folder"], self.__m_generation if winner else row["best"], winner)
            if mark == self.__m_drawn:
                return True
            self.__m_drawn = mark
            if not winner:
                model = self.__m_store.m_read_model(folder)
                self.__m_title.configure(text=f"{row['name']} \u00b7 front runner")
                self.__m_facts.configure(text=self.__m_describe(row, model))
                view = Network_From_Model(model) if model is not None else None
                fresh = row["state"] == "waiting"
                text = "This run has not started yet" if fresh else "No network yet"
                return self.__m_network.m_show(view, text)
            record = self.__m_records[self.__m_generation]
            number = int(record.get("generation", record.get("step", 0)))
            kept = "generation" in record
            genome = EvolutionRunFolder(folder).m_read_genome(number) if kept else None
            self.__m_title.configure(text=f"{row['name']} \u00b7 winner of generation {number:,}")
            facts = f"Error {record.get('dev_loss', 0.0):.3f}"
            facts += f", front runner {record['best_dev_loss']:.3f}"
            if "species" in record:
                facts += f"\n{int(record['species'])} species in this generation"
            if "batch" in record:
                scores = ", ".join(f"{value:.3f}" for value in record.get("batches", []))
                facts += f"\nBatch {record['batch']}, best on its scenes: {scores}"
            if record.get("hand_made"):
                facts += "\nDescends from one of your designs"
            self.__m_facts.configure(text=facts)
            return self.__m_network.m_show(
                Network_From_Genome(genome) if genome is not None else None,
                "This generation's network was not kept.\nRuns keep every winner from now on.",
            )
        except Exception:
            return False
        finally:
            pass

    def __m_describe(self, row: dict[str, Any], model: dict[str, Any] | None) -> str:
        """Return the facts about the front runner."""
        try:
            if model is None:
                return "Results appear here once the run has started."
            view = Network_Trim(Network_From_Model(model))
            links = len(view["links"])
            hidden = sum(1 for node in view["nodes"] if node["id"] >= model["outputs"])
            unused = len(model["layers"]) - model["outputs"] - hidden
            lines = []
            if row["rating"] is not None:
                lines.append(f"Rating {100 * row['rating']:.1f}")
            if row["auc"] is not None:
                lines.append(f"Speech {100 * row['auc']:.1f}")
            if row["resonance"] is not None:
                facts, rule = row["facts"], TrainingRating.s_Load(self.__m_store.m_root)
                lines.append(f"Resonance {100 * row['resonance']:.1f} (average voice: 50)")
                lines.append(f"Noise let through {facts['noise']:.0%}")
                problems = rule.m_problems(facts)
                lines.append("Accepted" if not problems else "Not accepted: " + ", ".join(problems))
            if row["best"] is not None:
                lines.append(f"Error {row['best']:.3f}")
            if model.get("generation"):
                lines.append(f"Found in generation {int(model['generation']):,}")
            if model.get("units"):
                depth, units = model["units"]
                lines.append(f"{depth} layer(s) of {units} units; the most important are drawn")
            else:
                depth = max(model["layers"])
                lines.append(f"{hidden} hidden neurons in {depth} layer(s), {links} links")
            lines += Overview_Layer_Search(row["status"])
            if row.get("origin"):
                lines.append(f"Started from {row['origin']}")
            if unused:
                lines.append(f"{unused} more have no effect and are not drawn")
            return "\n".join(lines)
        except Exception:
            return ""
        finally:
            pass

    def m_forget(self) -> bool:
        """Drop the picked run and generation: other runs are shown from now on."""
        try:
            self.__m_picked, self.__m_generation = "", -1
            self.__m_view.set(self.FRONT)
            return True
        except Exception:
            return False
        finally:
            pass

    def m_pick_run(self, index: int) -> bool:
        """Show another run."""
        try:
            self.__m_picked = self.__m_rows[index]["folder"]
            self.__m_generation = -1
            self.__m_view.set(self.FRONT)
            return self.m_refresh(self.__m_rows)
        except Exception:
            return False
        finally:
            pass

    def m_pick_record(self, index: int) -> bool:
        """Show the winner of one generation."""
        try:
            self.__m_generation = index
            self.__m_view.set(self.WINNER)
            if self.__m_table.selection() != (str(index),):
                self.__m_table.selection_set(str(index))
                self.__m_table.see(str(index))
            return self.m_refresh(self.__m_rows)
        except Exception:
            return False
        finally:
            pass

    def __m_table_picked(self, event: Any) -> bool:
        """A generation was clicked in the list."""
        try:
            del event
            chosen = self.__m_table.selection()
            if not chosen or int(chosen[0]) == self.__m_generation:
                return False
            return self.m_pick_record(int(chosen[0]))
        except Exception:
            return False
        finally:
            pass

    def __m_switch_side(self, value: str) -> bool:
        """Show the results or the training settings."""
        try:
            if value == self.SETTINGS:
                self.__m_facts.grid_remove()
                self.__m_holder.grid_remove()
                self.__m_settings.m_frame.grid(
                    row=3, column=0, rowspan=2, columnspan=2, sticky="nsew", padx=8, pady=(10, 12)
                )
            else:
                self.__m_settings.m_frame.grid_forget()
                self.__m_facts.grid()
                self.__m_holder.grid()
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_switch(self, value: str) -> bool:
        """Front runner or generation winner; without a choice the latest generation is shown."""
        try:
            if value == self.WINNER and self.__m_generation < 0 and self.__m_records:
                return self.m_pick_record(len(self.__m_records) - 1)
            return self.m_refresh(self.__m_rows)
        except Exception:
            return False
        finally:
            pass

    def __m_press_main(self) -> bool:
        """Start, pause, resume or continue the shown run."""
        try:
            row = self.__m_row
            if row is None:
                return False
            link = EvolutionRunFolder(Path(row["folder"]))
            if row["state"] == "running":
                self.__m_main.configure(text="Pausing\u2026", state="disabled")
                return link.m_send_command(link.PAUSE)
            if row["state"] == "paused":
                return link.m_send_command(link.RESUME)
            self.__m_main.configure(text="Starting\u2026", state="disabled")
            self.__m_on_start(row)
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_press_stop(self) -> bool:
        """Let the run save itself and end; it can be continued later."""
        try:
            if self.__m_row is None:
                return False
            self.__m_stop.configure(state="disabled")
            link = EvolutionRunFolder(Path(self.__m_row["folder"]))
            return link.m_send_command(link.STOP)
        except Exception:
            return False
        finally:
            pass

    def __m_press_edit(self) -> bool:
        """Open the shown network in the Design tab."""
        try:
            if self.__m_row is None:
                return False
            generation = -1
            if self.__m_view.get() == self.WINNER and self.__m_generation >= 0:
                generation = int(self.__m_records[self.__m_generation]["generation"])
            self.__m_on_edit(self.__m_row, generation)
            return True
        except Exception:
            return False
        finally:
            pass
