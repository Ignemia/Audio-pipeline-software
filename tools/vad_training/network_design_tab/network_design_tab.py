"""Edit a network by hand, try it out and send it into the next generation."""

import pickle
from pathlib import Path
from typing import Any

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.vad_training.child_options import ChildOptions
from tools.vad_training.design_inspector import DesignInspector
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.genome_editor import GenomeEditor
from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.network_canvas import NetworkCanvas
from tools.vad_training.network_canvas.utils import Network_From_Genome
from tools.vad_training.network_trial import NetworkTrial
from tools.vad_training.torch_module_host import TorchModuleHost


class NetworkDesignTab:
    """The edited network is a copy; nothing reaches the training before Send."""

    HELP: str = (
        "Drag from one neuron to another to connect them. Click a neuron or link to change it. "
        "Hold Shift and drag to move a neuron."
    )
    DESIGNS: str = "designs"

    def __init__(self, parent: Any, trial: NetworkTrial, scale: float) -> None:
        """Build the workspace inside parent."""
        try:
            self.__m_ui: Any = TorchModuleHost().m_require("customtkinter")
            self.__m_trial: NetworkTrial = trial
            self.__m_editor: GenomeEditor | None = None
            self.__m_original: Any = None
            self.__m_row: dict[str, Any] | None = None
            self.__m_item: tuple[int, ...] | None = None
            self.m_frame: Any = self.__m_ui.CTkFrame(parent, fg_color="transparent")
            self.m_frame.grid_columnconfigure(0, weight=1)
            self.m_frame.grid_rowconfigure(0, weight=1)
            self.m_frame.grid_columnconfigure(1, minsize=int(312 * scale))
            self.__m_build_canvas(scale)
            self.__m_build_side()
            self.__m_update()
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize NetworkDesignTab: {exc}") from exc
        finally:
            pass

    def __m_panel(self, parent: Any) -> Any:
        """Create a rounded panel."""
        try:
            return self.__m_ui.CTkFrame(
                parent, fg_color=T.PANEL, corner_radius=12, border_width=1, border_color=T.BORDER
            )
        except Exception:
            raise
        finally:
            pass

    def __m_button(self, parent: Any, text: str, action: Any, strong: bool = False) -> Any:
        """Create a button in the window's style."""
        try:
            return self.__m_ui.CTkButton(
                parent, text=text, command=action, height=32, corner_radius=8, width=20,
                font=T.s_Font(12, strong), fg_color=T.ACCENT if strong else T.RAISED,
                hover_color=T.ACCENT_LIGHT if strong else T.BORDER,
            )
        except Exception:
            raise
        finally:
            pass

    def __m_build_canvas(self, scale: float) -> bool:
        """Toolbar above the drawing."""
        try:
            panel = self.__m_panel(self.m_frame)
            panel.grid(row=0, column=0, sticky="nsew")
            panel.grid_columnconfigure(0, weight=1)
            panel.grid_rowconfigure(2, weight=1)
            bar = self.__m_ui.CTkFrame(panel, fg_color="transparent")
            bar.grid(row=0, column=0, sticky="ew", padx=14, pady=(12, 4))
            bar.grid_columnconfigure(9, weight=1)
            self.__m_tools: dict[str, Any] = {}
            for column, (name, action) in enumerate(
                (("Undo", self.__m_undo), ("Redo", self.__m_redo),
                 ("Add neuron", self.__m_add_neuron), ("Add layer", self.__m_add_layer),
                 ("Tidy up", self.__m_tidy), ("Start over", self.__m_start_over))
            ):
                button = self.__m_button(bar, name, action)
                button.grid(row=0, column=column, padx=(0, 8))
                self.__m_tools[name] = button
            self.__m_size: Any = self.__m_ui.CTkLabel(
                bar, text="", font=T.s_Font(12), text_color=T.MUTED
            )
            self.__m_size.grid(row=0, column=10, sticky="e")
            self.__m_ui.CTkLabel(
                panel, text=self.HELP, font=T.s_Font(11), text_color=T.MUTED, anchor="w"
            ).grid(row=1, column=0, sticky="ew", padx=16, pady=(0, 6))
            self.__m_canvas: NetworkCanvas = NetworkCanvas(panel, scale)
            self.__m_canvas.m_editable = True
            self.__m_canvas.m_on_pick = self.__m_pick
            self.__m_canvas.m_on_connect = self.__m_connect
            self.__m_canvas.m_widget.grid(row=2, column=0, sticky="nsew", padx=2, pady=(0, 10))
            self.__m_canvas.m_widget.configure(takefocus=True)
            for keys, action in (("<Delete>", self.__m_remove), ("<Control-z>", self.__m_undo),
                                 ("<Control-y>", self.__m_redo)):
                self.__m_canvas.m_widget.bind(keys, lambda _, run=action: run())
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_build_side(self) -> bool:
        """Inspector, trial and sending."""
        try:
            side = self.__m_ui.CTkFrame(self.m_frame, fg_color="transparent", width=300)
            side.grid(row=0, column=1, sticky="nsew", padx=(12, 0))
            side.grid_columnconfigure(0, weight=1)
            side.grid_rowconfigure(3, weight=1)
            top = self.__m_section(side, 0, "Selection")
            self.__m_inspector: DesignInspector = DesignInspector(
                top, self.__m_set_weight, self.__m_set_node, self.__m_split_link, self.__m_remove
            )
            middle = self.__m_section(side, 1, "Try it")
            self.__m_verdict: Any = self.__m_text(middle)
            self.__m_verdict.configure(text="Scores your version against the original.")
            self.__m_try: Any = self.__m_button(middle, "Try it out", self.__m_start_trial)
            self.__m_try.pack(fill="x", pady=(8, 0))
            bottom = self.__m_section(side, 2, "Send into the training")
            self.__m_options: ChildOptions = ChildOptions(bottom)
            self.__m_options.m_frame.pack(fill="x")
            self.__m_send: Any = self.__m_button(bottom, "Send to next generation",
                                                 self.m_send, True)
            self.__m_send.pack(fill="x", pady=(12, 0))
            self.__m_note: Any = self.__m_text(bottom)
            self.__m_note.pack_configure(pady=(8, 0))
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_section(self, side: Any, row: int, title: str) -> Any:
        """Create a titled card and return its content area."""
        try:
            card = self.__m_panel(side)
            card.grid(row=row, column=0, sticky="ew", pady=(0, 12))
            self.__m_ui.CTkLabel(
                card, text=title, font=T.s_Font(13, True), text_color=T.TEXT
            ).pack(anchor="w", padx=14, pady=(10, 2))
            area = self.__m_ui.CTkFrame(card, fg_color="transparent")
            area.pack(fill="x", padx=14, pady=(0, 12))
            return area
        except Exception:
            raise
        finally:
            pass

    def __m_text(self, parent: Any) -> Any:
        """Create a wrapping text line."""
        try:
            label = self.__m_ui.CTkLabel(
                parent, text="", font=T.s_Font(12), text_color=T.MUTED, justify="left",
                anchor="w", wraplength=264,
            )
            label.pack(fill="x")
            return label
        except Exception:
            raise
        finally:
            pass

    def m_load(self, genome: Any, row: dict[str, Any], origin: str = "") -> bool:
        """Start editing a copy of a network from a run."""
        try:
            self.__m_editor = GenomeEditor(genome)
            self.__m_original, self.__m_row, self.__m_item = genome, row, None
            self.__m_canvas.m_forget_places()
            self.__m_canvas.m_select(None)
            self.__m_verdict.configure(text="Scores your version against the original.")
            self.__m_note.configure(text=f"Started from {origin}.", text_color=T.MUTED)
            return self.__m_update()
        except Exception as exc:
            return self.__m_say(str(exc), T.DANGER)
        finally:
            pass

    def m_refresh(self, row: dict[str, Any] | None) -> bool:
        """Follow the run's state and pick up a finished trial."""
        try:
            if row is not None:
                self.__m_row = row
            result = self.__m_trial.m_take()
            if result is not None:
                self.__m_try.configure(state="normal", text="Try it out")
                self.__m_show_verdict(result)
            return True
        except Exception:
            return False
        finally:
            pass

    def m_get_folder(self) -> str:
        """Return the run the edited network belongs to."""
        try:
            return "" if self.__m_row is None else str(self.__m_row["folder"])
        except Exception:
            return ""
        finally:
            pass

    def m_send(self) -> bool:
        """Queue the manual child; a paused run stays paused until it is resumed."""
        try:
            if self.__m_editor is None or self.__m_row is None:
                return False
            checked = self.__m_editor.m_check()
            if checked.m_is_err():
                return self.__m_say(checked.m_get_message(), T.DANGER)
            if self.__m_row["state"] not in ("running", "paused"):
                return self.__m_say(
                    f"{self.__m_row['name']} is not training. Continue it first, then send.",
                    T.WARNING,
                )
            population = int(self.__m_row["status"].get("population", 1000))
            genome = self.__m_editor.m_get_genome()
            batches = int(self.__m_row["status"].get("batches", 1))
            request = self.__m_options.m_request(
                genome, self.__m_original.key, population, batches
            )
            link = EvolutionRunFolder(Path(self.__m_row["folder"]))
            if not link.m_send_command(link.CHILD, request):
                return self.__m_say("The run's folder could not be written.", T.DANGER)
            self.__m_keep_design(genome)
            wait = " once you resume it" if self.__m_row["state"] == "paused" else ""
            return self.__m_say(
                f"Sent. It joins the next generation of {self.__m_row['name']}{wait}.", T.SUCCESS
            )
        except ValueError as exc:
            return self.__m_say(str(exc), T.DANGER)
        finally:
            pass

    def __m_keep_design(self, genome: Any) -> bool:
        """Store what was sent, so it can be looked up later."""
        try:
            folder = Path(self.m_get_folder()) / self.DESIGNS
            folder.mkdir(parents=True, exist_ok=True)
            number = len(list(folder.glob("*.pkl"))) + 1
            (folder / f"{number:04d}.pkl").write_bytes(pickle.dumps(genome))
            return True
        except OSError:
            return False
        finally:
            pass

    def __m_say(self, text: str, colour: str) -> bool:
        """Show a message below the Send button."""
        try:
            self.__m_note.configure(text=text, text_color=colour)
            return colour == T.SUCCESS
        except Exception:
            return False
        finally:
            pass

    def __m_update(self) -> bool:
        """Redraw the network and the inspector."""
        try:
            editor = self.__m_editor
            ready = "normal" if editor is not None else "disabled"
            for button in (*self.__m_tools.values(), self.__m_try, self.__m_send):
                button.configure(state=ready)
            if editor is None:
                return self.__m_canvas.m_show(
                    None, "Open a NEAT run and press \u201cModify network\u201d"
                )
            genome = editor.m_get_genome()
            checked = editor.m_check()
            self.__m_size.configure(
                text=checked.m_get_message(), text_color=T.MUTED if checked.m_is_ok() else T.DANGER
            )
            self.__m_canvas.m_show(Network_From_Genome(genome))
            self.__m_item = self.__m_inspector.m_show(genome, self.__m_item)
            return True
        except Exception as exc:
            return self.__m_say(str(exc), T.DANGER)
        finally:
            pass

    def __m_apply(self, result: Any) -> bool:
        """Show the outcome of an edit; a refused edit gives its reason."""
        try:
            if result.m_is_err():
                self.__m_say(result.m_get_message(), T.WARNING)
            else:
                self.__m_say("", T.MUTED)
            return self.__m_update()
        except Exception:
            return False
        finally:
            pass

    def __m_pick(self, item: tuple[int, ...] | None) -> bool:
        """Something was clicked in the drawing."""
        try:
            self.__m_canvas.m_widget.focus_set()
            if self.__m_editor is None:
                return False
            self.__m_item = self.__m_inspector.m_show(self.__m_editor.m_get_genome(), item)
            return self.__m_item is not None
        except Exception:
            return False
        finally:
            pass

    def __m_connect(self, source: int, target: int) -> bool:
        """A link was drawn."""
        try:
            if self.__m_editor is None:
                return False
            result = self.__m_editor.m_add_link(source, target, 1.0)
            if result.m_is_ok():
                self.__m_item = (source, target)
                self.__m_canvas.m_select(self.__m_item)
            return self.__m_apply(result)
        except Exception:
            return False
        finally:
            pass

    def __m_set_weight(self, value: float) -> bool:
        """The strength slider was released."""
        try:
            if self.__m_editor is None or self.__m_item is None or len(self.__m_item) != 2:
                return False
            return self.__m_apply(self.__m_editor.m_set_weight(*self.__m_item, value))
        except Exception:
            return False
        finally:
            pass

    def __m_set_node(self, bias: float, memory: float) -> bool:
        """Bias or memory was changed."""
        try:
            if self.__m_editor is None or self.__m_item is None:
                return False
            return self.__m_apply(self.__m_editor.m_set_node(self.__m_item[0], bias, memory))
        except Exception:
            return False
        finally:
            pass

    def __m_split_link(self) -> bool:
        """Insert a neuron on the selected link."""
        try:
            if self.__m_editor is None or self.__m_item is None or len(self.__m_item) != 2:
                return False
            return self.__m_apply(self.__m_editor.m_split_link(*self.__m_item))
        except Exception:
            return False
        finally:
            pass

    def __m_remove(self) -> bool:
        """Remove the selected neuron or link."""
        try:
            if self.__m_editor is None or self.__m_item is None:
                return False
            return self.__m_apply(self.__m_editor.m_remove(self.__m_item))
        except Exception:
            return False
        finally:
            pass

    def __m_add_neuron(self) -> bool:
        """Add a free neuron and select it."""
        try:
            if self.__m_editor is None:
                return False
            result = self.__m_editor.m_add_node(0)
            if result.m_is_ok():
                self.__m_item = (result.m_get_data() or 0,)
                self.__m_canvas.m_select(self.__m_item)
            return self.__m_apply(result)
        except Exception:
            return False
        finally:
            pass

    def __m_add_layer(self) -> bool:
        """Add a layer behind the last hidden one (or behind the inputs)."""
        try:
            if self.__m_editor is None:
                return False
            layers = self.__m_editor.m_get_layers()
            hidden = [depth for key, depth in layers.items() if key >= N.OUTPUT_COUNT]
            return self.__m_apply(self.__m_editor.m_add_layer(max(hidden, default=-1), 2))
        except Exception:
            return False
        finally:
            pass

    def __m_undo(self) -> bool:
        """One step back."""
        try:
            return self.__m_editor is not None and self.__m_editor.m_undo() and self.__m_update()
        except Exception:
            return False
        finally:
            pass

    def __m_redo(self) -> bool:
        """One step forward."""
        try:
            return self.__m_editor is not None and self.__m_editor.m_redo() and self.__m_update()
        except Exception:
            return False
        finally:
            pass

    def __m_tidy(self) -> bool:
        """Put moved neurons back into the automatic layout."""
        try:
            return self.__m_canvas.m_forget_places()
        except Exception:
            return False
        finally:
            pass

    def __m_start_over(self) -> bool:
        """Undo everything; Redo brings it back."""
        try:
            while self.__m_editor is not None and self.__m_editor.m_undo():
                pass
            return self.__m_update()
        except Exception:
            return False
        finally:
            pass

    def __m_start_trial(self) -> bool:
        """Score the edited network in the background."""
        try:
            if self.__m_editor is None or self.__m_row is None:
                return False
            edited = pickle.loads(pickle.dumps(self.__m_editor.m_get_genome()))
            self.__m_try.configure(state="disabled", text="Scoring\u2026")
            return self.__m_trial.m_start(edited, self.__m_original, Path(self.__m_row["folder"]))
        except Exception:
            return False
        finally:
            pass

    def __m_show_verdict(self, result: dict[str, Any]) -> bool:
        """Put the two scores side by side."""
        try:
            if "error" in result:
                self.__m_verdict.configure(text=f"Not possible: {result['error']}")
                return False
            new, old = result["edited"], result["original"]
            gain = 100 * (new["score"] - old["score"])
            better = new["error"] < old["error"]
            same = abs(new["error"] - old["error"]) < 5e-4
            verdict = "Better than the original." if better else "Worse than the original."
            tint = T.SUCCESS if better else T.WARNING
            if same:
                verdict, tint = "No real difference to the original.", T.MUTED
            self.__m_verdict.configure(
                text=f"Speech score {100 * new['score']:.1f} ({gain:+.1f})\n"
                     f"Resonance {100 * new['resonance']:.1f} (was {100 * old['resonance']:.1f})\n"
                     f"Noise let through {new['noise']:.0%} (was {old['noise']:.0%})\n"
                     f"Error {new['error']:.3f} (was {old['error']:.3f})\n{verdict}",
                text_color=tint,
            )
            return better
        except Exception:
            return False
        finally:
            pass
