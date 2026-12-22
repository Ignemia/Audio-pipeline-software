"""Edit a network by hand, try it out and send it into the next generation."""

import pickle
from pathlib import Path
from typing import Any

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.vad_training.child_options import ChildOptions
from tools.vad_training.design_inspector import DesignInspector
from tools.vad_training.design_library import DesignLibrary
from tools.vad_training.design_store import DesignStore
from tools.vad_training.genome_editor import GenomeEditor
from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.network_canvas import NetworkCanvas
from tools.vad_training.network_canvas.utils import Network_From_Genome
from tools.vad_training.network_design_tab.utils import (
    Design_Button,
    Design_Text,
    Design_Verdict,
)
from tools.vad_training.network_trial import NetworkTrial
from tools.vad_training.pretrain_job import PretrainJob
from tools.vad_training.pretrain_panel import PretrainPanel
from tools.vad_training.torch_module_host import TorchModuleHost


class NetworkDesignTab:
    """The edited network is a copy; nothing reaches the training before Send.

    Every edit is kept as a draft, so closing the window loses nothing.
    """

    HELP: str = (
        "Drag from one neuron to another to connect them. Click a neuron or link to change it. "
        "Hold Shift and drag to move a neuron."
    )
    SEND: str = "Send to next generation"

    def __init__(
        self, parent: Any, trial: NetworkTrial, scale: float, store: DesignStore, job: PretrainJob
    ) -> None:
        """Build the workspace inside parent."""
        try:
            self.__m_ui: Any = TorchModuleHost().m_require("customtkinter")
            self.__m_trial: NetworkTrial = trial
            self.__m_store: DesignStore = store
            self.__m_rows: list[dict[str, Any]] = []
            self.__m_origin: str = ""
            self.__m_saved: bool = True
            self.__m_editor: GenomeEditor | None = None
            self.__m_original: Any = None
            self.__m_row: dict[str, Any] | None = None
            self.__m_item: tuple[int, ...] | None = None
            self.m_frame: Any = self.__m_ui.CTkFrame(parent, fg_color="transparent")
            self.m_frame.grid_columnconfigure(0, weight=1)
            self.m_frame.grid_rowconfigure(0, weight=1)
            self.m_frame.grid_columnconfigure(1, minsize=int(312 * scale))
            self.__m_build_canvas(scale)
            self.__m_build_side(job)
            draft = store.m_read_draft()
            if draft is None or not self.__m_take(draft, "Your last design is back."):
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
                button = Design_Button(self.__m_ui, bar, name, action)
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

    def __m_build_side(self, job: PretrainJob) -> bool:
        """Inspector, trial and sending."""
        try:
            side = self.__m_ui.CTkScrollableFrame(
                self.m_frame, fg_color="transparent", width=300, scrollbar_button_color=T.APP
            )
            side.grid(row=0, column=1, sticky="nsew", padx=(12, 0))
            side.grid_columnconfigure(0, weight=1)
            shelf = self.__m_section(side, 0, "Your designs")
            self.__m_library: DesignLibrary = DesignLibrary(
                shelf, self.__m_store, self.m_open, self.m_save
            )
            self.__m_library.m_frame.pack(fill="x")
            top = self.__m_section(side, 1, "Selection")
            self.__m_inspector: DesignInspector = DesignInspector(
                top, self.__m_set_weight, self.__m_set_node, self.__m_split_link, self.__m_remove
            )
            middle = self.__m_section(side, 2, "Try it")
            self.__m_verdict: Any = Design_Text(self.__m_ui, middle)
            self.__m_verdict.configure(text="Scores your version against the original.")
            self.__m_try: Any = Design_Button(
                self.__m_ui, middle, "Try it out", self.__m_start_trial
            )
            self.__m_try.pack(fill="x", pady=(8, 0))
            bottom = self.__m_section(side, 3, "Send into the training")
            self.__m_options: ChildOptions = ChildOptions(bottom)
            self.__m_options.m_frame.pack(fill="x")
            self.__m_send: Any = Design_Button(self.__m_ui, bottom, self.SEND, self.m_send, True)
            self.__m_pretrain: PretrainPanel = PretrainPanel(bottom, job, lambda on: (
                self.__m_send.configure(text="Pretrain and send" if on else self.SEND)
            ))
            self.__m_pretrain.m_frame.pack(fill="x")
            self.__m_send.pack(fill="x", pady=(12, 0))
            self.__m_note: Any = Design_Text(self.__m_ui, bottom)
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

    def m_load(self, genome: Any, row: dict[str, Any], origin: str = "") -> bool:
        """Start editing a copy of a network from a run."""
        try:
            design = {"genome": genome, "original": genome, "origin": origin,
                      "folder": row["folder"]}
            return self.__m_take(design, f"Started from {origin}.")
        except Exception as exc:
            return self.__m_say(str(exc), T.DANGER)
        finally:
            pass

    def m_open(self, path: Path) -> bool:
        """Put a saved design on the drawing board."""
        try:
            design = self.__m_store.m_open(path)
            if design is None:
                return self.__m_say("This design cannot be read.", T.DANGER)
            return self.__m_take(design, f"Saved design, made from {design['origin']}.")
        except Exception as exc:
            return self.__m_say(str(exc), T.DANGER)
        finally:
            pass

    def m_save(self) -> bool:
        """Add the network on the drawing board to the saved designs."""
        try:
            if self.__m_editor is None or self.__m_row is None:
                return False
            self.__m_saved = self.__m_store.m_save(
                self.__m_editor.m_get_genome(), self.__m_original, self.__m_origin,
                self.m_get_folder(),
            )
            self.__m_library.m_refresh()
            if not self.__m_saved:
                return self.__m_say("The design could not be saved.", T.DANGER)
            return self.__m_say("Saved to your designs.", T.SUCCESS)
        except Exception as exc:
            return self.__m_say(str(exc), T.DANGER)
        finally:
            pass

    def __m_take(self, design: dict[str, Any], text: str) -> bool:
        """Edit a design; changes to the one before are saved first."""
        try:
            if not self.__m_saved:
                self.m_save()
            self.__m_editor = GenomeEditor(design["genome"])
            self.__m_original, self.__m_item = design["original"], None
            self.__m_origin = design["origin"]
            self.__m_row = {"folder": design["folder"]}
            self.__m_saved = True
            self.__m_canvas.m_forget_places()
            self.__m_canvas.m_select(None)
            self.__m_verdict.configure(text="Scores your version against the original.")
            self.__m_note.configure(text=text, text_color=T.MUTED)
            return self.__m_update()
        except Exception as exc:
            return self.__m_say(str(exc), T.DANGER)
        finally:
            pass

    def m_refresh(self, rows: list[dict[str, Any]]) -> bool:
        """Follow the NEAT runners and pick up a finished trial."""
        try:
            self.__m_rows = rows
            self.__m_options.m_set_runners([row["name"] for row in rows])
            self.__m_library.m_refresh()
            self.__m_pretrain.m_refresh()
            result = self.__m_trial.m_take()
            if result is not None:
                self.__m_try.configure(state="normal", text="Try it out")
                text, colour = Design_Verdict(result)
                self.__m_verdict.configure(text=text, text_color=colour)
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
        """Send to the chosen runners; those that do not train get it when they start next."""
        try:
            if self.__m_editor is None:
                return False
            checked = self.__m_editor.m_check()
            if checked.m_is_err():
                return self.__m_say(checked.m_get_message(), T.DANGER)
            genome, chosen = self.__m_editor.m_get_genome(), self.__m_options.m_get_runners()
            plan = []
            for row in (row for row in self.__m_rows if row["name"] in chosen):
                size = self.__m_store.m_measure(row)
                plan.append((row, self.__m_options.m_request(
                    genome, self.__m_original.key, *size, self.__m_pretrain.m_is_on()
                )))
            if not plan:
                return self.__m_say("There is no NEAT runner to send it to.", T.WARNING)
            if not self.__m_saved:
                self.m_save()
            if self.__m_pretrain.m_is_on():
                started = self.__m_pretrain.m_start(self.__m_store.m_read_draft(), plan)
                return self.__m_say(started, T.SUCCESS)
            now, later = [], []
            for row, request in plan:
                (now if self.__m_store.m_send(row, request) else later).append(row["name"])
            self.__m_library.m_refresh()
            text = f"Sent. It joins the next generation of {', '.join(now)}. " if now else ""
            text += f"It waits for the next start of {', '.join(later)}." if later else ""
            return self.__m_say(text.strip(), T.SUCCESS)
        except (ValueError, OSError) as exc:
            return self.__m_say(str(exc), T.DANGER)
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
            self.__m_library.m_enable_save(editor is not None)
            if editor is None:
                return self.__m_canvas.m_show(
                    None, "Open a NEAT run and press \u201cModify network\u201d, or a saved design"
                )
            genome = editor.m_get_genome()
            self.__m_store.m_save_draft(
                genome, self.__m_original, self.__m_origin, self.m_get_folder()
            )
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
            self.__m_saved = self.__m_saved and result.m_is_err()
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
