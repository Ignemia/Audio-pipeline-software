"""One method's tab: its runs, the chosen network, the curve and every generation."""

from collections.abc import Callable
from pathlib import Path
from typing import Any

from tools.vad_training.evolution_overview_tab.utils import Overview_Describe, Overview_Step
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.evolution_run_store import EvolutionRunStore
from tools.vad_training.generation_table import GenerationTable
from tools.vad_training.liked_bar import LikedBar
from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.network_canvas import NetworkCanvas
from tools.vad_training.network_canvas.utils import (
    Network_From_Genome,
    Network_From_Model,
)
from tools.vad_training.population_evaluator.utils import Population_Size
from tools.vad_training.population_view import PopulationView
from tools.vad_training.run_card import RunCard
from tools.vad_training.score_chart import ScoreChart
from tools.vad_training.settings_panel import SettingsPanel
from tools.vad_training.teacher_rating import TeacherRating
from tools.vad_training.torch_module_host import TorchModuleHost
from tools.vad_training.window_memory import WindowMemory


class EvolutionOverviewTab:
    """Front runner: best so far on fixed scenes. Winner: best of one generation's own scenes.

    Population: every network of every generation, with the ways they bred.
    """

    FRONT: str = "Front runner"
    WINNER: str = "Generation winner"
    POPULATION: str = "Population"
    RESULTS: str = "Results"
    SETTINGS: str = "Training settings"

    def __init__(
        self, parent: Any, store: EvolutionRunStore, name: str, scale: float,
        on_edit: Callable[..., Any], on_start: Callable[[dict[str, Any]], Any],
        on_message: Callable[[str], Any], memory: WindowMemory,
    ) -> None:
        """Build the page for one phase of the plan."""
        try:
            self.__m_ui: Any = TorchModuleHost().m_require("customtkinter")
            self.__m_store: EvolutionRunStore = store
            self.m_name: str = name
            self.__m_on_edit: Callable[..., Any] = on_edit
            self.__m_on_start: Callable[[dict[str, Any]], Any] = on_start
            self.m_on_hand: Callable[[], Any] = bool  # told of every choice by hand
            self.__m_picked: str = ""
            self.__m_row: dict[str, Any] | None = None
            self.__m_records: list[dict[str, Any]] = []
            self.__m_generation: int = -1
            self.__m_drawn: Any = None
            self.__m_met_genome: Any = None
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
                head, values=[self.FRONT, self.WINNER, self.POPULATION], command=self.__m_switch,
                font=T.s_Font(12), fg_color=T.RAISED, selected_color=T.ACCENT,
                selected_hover_color=T.ACCENT_LIGHT, unselected_color=T.RAISED,
            )
            self.__m_view.set(self.FRONT)
            self.__m_view.grid(row=0, column=1, sticky="e")
            self.__m_network: NetworkCanvas = NetworkCanvas(panel, scale)
            self.__m_network.m_widget.grid(row=1, column=0, sticky="nsew", padx=2)
            self.__m_legend: Any = self.__m_ui.CTkLabel(
                panel, text="Error on the development scenes \u00b7 lower is better \u00b7 "
                "stripes: batches with their own scenes \u00b7 click to look at a generation",
                font=T.s_Font(11), text_color=T.MUTED, anchor="w",
            )
            self.__m_legend.grid(row=2, column=0, sticky="ew", padx=16, pady=(8, 0))
            self.__m_chart: ScoreChart = ScoreChart(panel, scale)
            self.__m_chart.m_widget.grid(row=3, column=0, sticky="ew", padx=8, pady=(0, 8))
            self.__m_chart.m_on_pick = self.m_pick_record
            self.__m_population: PopulationView = PopulationView(panel, scale, self.__m_met)
            self.__m_population.m_frame.grid(row=4, column=0, sticky="ew", pady=(0, 8))
            self.__m_population.m_frame.grid_remove()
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
            self.__m_likes: LikedBar = LikedBar(
                panel, self.__m_store, self.__m_press_edit, on_message
            )
            self.__m_main.grid(row=0, column=0, sticky="ew", padx=(14, 5), pady=(14, 8))
            self.__m_stop.grid(row=0, column=1, sticky="ew", padx=(5, 14), pady=(14, 8))
            self.__m_likes.m_frame.grid(row=1, column=0, columnspan=2, sticky="ew", padx=14)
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
            self.__m_table: GenerationTable = GenerationTable(panel, self.__m_table_picked)
            self.__m_table.m_frame.grid(
                row=4, column=0, columnspan=2, sticky="nsew", padx=(14, 6), pady=(0, 12)
            )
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
                if self.__m_generation >= 0:  # that generation belongs to a run of another round
                    self.m_forget()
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
            self.__m_table.m_show(shown["folder"], self.__m_records)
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
            known = row["auc"] is not None
            editable = method == "neat" and known
            self.__m_likes.m_edit.configure(state="normal" if editable else "disabled")
            if self.__m_view.get() != self.POPULATION:
                self.__m_likes.m_show(row if known else None, self.__m_shown_generation())
            if method == "gru":  # it does not evolve
                self.__m_view.grid_remove()
                if self.__m_view.get() == self.POPULATION:
                    self.__m_view.set(self.FRONT)
                    self.__m_place_charts()
            else:
                self.__m_view.grid()
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_update_network(self, row: dict[str, Any]) -> bool:
        """Draw the front runner, the picked generation's winner, or the picked network."""
        try:
            crowd = self.__m_view.get() == self.POPULATION
            if crowd:
                again, self.__m_drawn = self.__m_drawn != self.POPULATION, self.POPULATION
                return self.__m_population.m_show(row, self.__m_records, again)
            winner = self.__m_view.get() == self.WINNER and self.__m_generation >= 0
            folder = Path(row["folder"])
            mark = (row["folder"], self.__m_generation if winner else -1, row["best"], row["state"],
                    row.get("ended"), str(row["status"].get("liked")), row["rating"])
            if mark == self.__m_drawn:
                return True
            self.__m_drawn = mark
            record = self.__m_records[self.__m_generation] if winner else {}
            # the front runner, also for a picked step of a GRU (those count generations too)
            if "step" in record or "generation" not in record:
                model = self.__m_store.m_read_model(folder)
                self.__m_title.configure(text=f"{row['name']} \u00b7 front runner")
                step = Overview_Step(self.__m_records, self.__m_generation) if winner else ""
                self.__m_facts.configure(text=f"{step}\n\n".lstrip() + Overview_Describe(
                    row, model, TeacherRating.s_LoadFor(self.__m_store.m_root, row["spec"])
                ))
                view = Network_From_Model(model) if model is not None else None
                fresh = row["state"] == "waiting"
                text = "No network yet"
                if fresh:
                    text = "Not started yet: GRU goes first, then HYBRID, then NEAT"
                return self.__m_network.m_show(view, text)
            number = int(record["generation"])
            genome = EvolutionRunFolder(folder).m_read_genome(number)
            self.__m_title.configure(text=f"{row['name']} \u00b7 winner of generation {number:,}")
            facts = f"Error {record.get('dev_loss', 0.0):.3f}"
            facts += f", front runner {record['best_dev_loss']:.3f}"
            if genome is not None:
                size = Population_Size(genome)
                facts += f"\n{size['neurons']:,} hidden neurons, {size['links']:,} connections"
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

    def m_forget(self) -> bool:
        """Drop the picked run and generation: other runs are shown from now on."""
        try:
            self.__m_picked, self.__m_generation = "", -1
            if self.__m_view.get() == self.WINNER:
                self.__m_view.set(self.FRONT)
            return True
        except Exception:
            return False
        finally:
            pass

    def m_follow(self, folder: str) -> bool:
        """Show one run's front runner from the next refresh on; no choice by hand."""
        try:
            self.__m_picked, self.__m_generation = folder, -1
            self.__m_view.set(self.FRONT)
            self.__m_place_charts()
            return True
        except Exception:
            return False
        finally:
            pass

    def m_pick_run(self, index: int) -> bool:
        """Show another run."""
        try:
            self.m_on_hand()
            self.__m_picked = self.__m_rows[index]["folder"]
            self.__m_generation = -1
            gradient = self.__m_rows[index]["spec"].get("kind") == "gru"
            if gradient or self.__m_view.get() == self.WINNER:  # the population stays in view
                self.__m_view.set(self.FRONT)
            self.__m_place_charts()
            return self.m_refresh(self.__m_rows)
        except Exception:
            return False
        finally:
            pass

    def m_pick_record(self, index: int) -> bool:
        """Show the winner of one generation."""
        try:
            self.m_on_hand()
            self.__m_generation = index
            if self.__m_row is not None:  # stay with this run, even when another one leads later
                self.__m_picked = self.__m_row["folder"]
            self.__m_view.set(self.WINNER)
            self.__m_place_charts()
            self.__m_table.m_select(index)
            return self.m_refresh(self.__m_rows)
        except Exception:
            return False
        finally:
            pass

    def __m_table_picked(self, index: int) -> bool:
        """A generation was clicked in the list."""
        try:
            return index != self.__m_generation and self.m_pick_record(index)
        except Exception:
            return False
        finally:
            pass

    def __m_met(self, genome: Any, title: str, facts: str) -> bool:
        """A network was picked in the population: draw it, and let the user like or edit it."""
        try:
            if self.__m_view.get() != self.POPULATION:
                return False  # read in the background; meanwhile the view has changed
            self.__m_met_genome = genome
            self.__m_title.configure(text=title)
            self.__m_facts.configure(text=facts)
            self.__m_likes.m_show_network(
                self.__m_row, genome, self.__m_population.m_get_origin()
            )
            view = Network_From_Genome(genome) if genome is not None else None
            return self.__m_network.m_show(view, self.__m_population.GONE if facts else "")
        except Exception:
            return False
        finally:
            pass

    def __m_place_charts(self) -> bool:
        """Show the dots of all networks, or the curve of the best ones."""
        try:
            crowd = self.__m_view.get() == self.POPULATION
            for widget, wanted in (
                (self.__m_population.m_frame, crowd), (self.__m_legend, not crowd),
                (self.__m_chart.m_widget, not crowd),
            ):
                if wanted:
                    widget.grid()
                else:
                    widget.grid_remove()
            return crowd
        except Exception:
            return False
        finally:
            pass

    def __m_switch_side(self, value: str) -> bool:
        """Show the results or the training settings."""
        try:
            self.m_on_hand()
            if value == self.SETTINGS:
                self.__m_facts.grid_remove()
                self.__m_table.m_frame.grid_remove()
                self.__m_settings.m_frame.grid(
                    row=3, column=0, rowspan=2, columnspan=2, sticky="nsew", padx=8, pady=(10, 12)
                )
            else:
                self.__m_settings.m_frame.grid_forget()
                self.__m_facts.grid()
                self.__m_table.m_frame.grid()
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_switch(self, value: str) -> bool:
        """Change the view; without a picked generation the latest winner is shown."""
        try:
            self.m_on_hand()
            self.__m_place_charts()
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
            crowd = self.__m_view.get() == self.POPULATION
            genome = self.__m_met_genome if crowd else None
            origin = self.__m_population.m_get_origin() if crowd else ""
            self.__m_on_edit(self.__m_row, self.__m_shown_generation(), genome, origin)
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_shown_generation(self) -> int:
        """Return the generation whose winner is drawn, -1 for the front runner."""
        try:
            if self.__m_view.get() == self.WINNER and self.__m_generation >= 0:
                record = self.__m_records[self.__m_generation]
                return -1 if "step" in record else int(record["generation"])
            return -1
        except (IndexError, KeyError):
            return -1
        finally:
            pass
