"""Edit a network by hand, try it out and send it into the next generation."""

import pickle
from pathlib import Path
from typing import Any

from tools.vad_training.child_options import ChildOptions
from tools.vad_training.design_board import DesignBoard
from tools.vad_training.design_library import DesignLibrary
from tools.vad_training.design_store import DesignStore
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.genome_editor import GenomeEditor
from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.network_design_tab.utils import (
    Design_Button,
    Design_Text,
    Design_Verdict,
)
from tools.vad_training.network_trial import NetworkTrial
from tools.vad_training.pretrain_job import PretrainJob
from tools.vad_training.pretrain_panel import PretrainPanel
from tools.vad_training.pretrained_gallery import PretrainedGallery
from tools.vad_training.torch_module_host import TorchModuleHost


class NetworkDesignTab:
    """The edited network is a copy; nothing reaches the training before Send.

    Every edit is kept as a draft, so closing the window loses nothing.
    """

    SEND: str = "Send to next generation"
    COMPARE: str = "Scores your version against the original."
    COMPARE_BEST: str = "Scores your network against the best NEAT network."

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
            self.__m_original: Any = None
            self.__m_row: dict[str, Any] | None = None
            self.m_frame: Any = self.__m_ui.CTkFrame(parent, fg_color="transparent")
            self.m_frame.grid_columnconfigure(0, weight=1)
            self.m_frame.grid_rowconfigure(0, weight=1)
            self.m_frame.grid_columnconfigure(1, minsize=int(312 * scale))
            self.__m_board: DesignBoard = DesignBoard(
                self.m_frame, scale, self.m_new, self.__m_changed, self.__m_say
            )
            self.__m_board.m_frame.grid(row=0, column=0, sticky="nsew")
            self.__m_gallery: PretrainedGallery = PretrainedGallery(
                self.m_frame, scale, lambda design: self.__m_take(
                    design, f"This is a copy of {design['origin']}."
                )
            )
            self.__m_build_side(job)
            draft = store.m_read_draft()
            if draft is None or not self.__m_take(draft, "Your last design is back."):
                self.__m_changed(False)
                self.__m_board.m_update()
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
            self.__m_board.m_inspect(top)
            middle = self.__m_section(side, 2, "Try it")
            self.__m_verdict: Any = Design_Text(self.__m_ui, middle)
            self.__m_verdict.configure(text=self.COMPARE)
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
            ), lambda: self.m_show_pretrained(job))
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

    def m_new(self) -> bool:
        """Start a design from nothing but the inputs and outputs; it is compared with the best."""
        try:
            rated = [row for row in self.__m_rows if row.get("rating") is not None]
            best = max(rated, key=lambda row: row["rating"], default=None)
            folder = self.m_get_folder() if best is None else best["folder"]
            pattern = EvolutionRunFolder(Path(folder)).m_read_genome() if folder else None
            if pattern is None:
                return self.__m_say("A NEAT run has to find its first network before.", T.WARNING)
            design = {"genome": GenomeEditor.s_Blank(pattern), "original": None,
                      "origin": "your own design", "folder": folder}
            return self.__m_take(design, "A new design. Connect the inputs with the outputs, "
                                         "directly or over neurons that you add.")
        except Exception as exc:
            return self.__m_say(str(exc), T.DANGER)
        finally:
            pass

    def m_show_pretrained(self, job: PretrainJob) -> bool:
        """Show the networks that the last pretraining found and sent."""
        try:
            if self.__m_gallery.m_open(job.m_results()):
                return True
            return self.__m_say("The networks of this pretraining were not kept.", T.WARNING)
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
            editor = self.__m_board.m_get_editor()
            if editor is None or self.__m_row is None:
                return False
            self.__m_saved = self.__m_store.m_save(
                editor.m_get_genome(), self.__m_original, self.__m_origin,
                self.m_get_folder(), self.__m_board.m_get_places(),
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
            self.__m_original = design["original"]
            self.__m_origin = design["origin"]
            self.__m_row = {"folder": design["folder"]}
            self.__m_saved = True
            self.__m_gallery.m_close()
            self.__m_verdict.configure(text_color=T.MUTED, text=(
                self.COMPARE_BEST if self.__m_original is None else self.COMPARE
            ))
            self.__m_note.configure(text=text, text_color=T.MUTED)
            return self.__m_board.m_load(design["genome"], design.get("places") or {})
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
            editor = self.__m_board.m_get_editor()
            if editor is None:
                return False
            checked = editor.m_check()
            if checked.m_is_err():
                return self.__m_say(checked.m_get_message(), T.DANGER)
            genome, chosen = editor.m_get_genome(), self.__m_options.m_get_runners()
            plan = []
            for row in (row for row in self.__m_rows if row["name"] in chosen):
                size = self.__m_store.m_measure(row)
                plan.append((row, self.__m_options.m_request(
                    genome, getattr(self.__m_original, "key", genome.key), *size,
                    self.__m_pretrain.m_is_on(),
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

    def __m_changed(self, edited: bool) -> bool:
        """Follow the drawing board: keep a draft, and switch what needs a network."""
        try:
            self.__m_saved = self.__m_saved and not edited
            ready = self.__m_board.m_get_editor() is not None
            for button in (self.__m_try, self.__m_send):
                button.configure(state="normal" if ready else "disabled")
            self.__m_library.m_enable_save(ready)
            return self.__m_keep_draft()
        except Exception:
            return False
        finally:
            pass

    def __m_keep_draft(self) -> bool:
        """Remember the network and where its neurons are, for the next start of the window."""
        try:
            editor = self.__m_board.m_get_editor()
            return editor is not None and self.__m_store.m_save_draft(
                editor.m_get_genome(), self.__m_original, self.__m_origin,
                self.m_get_folder(), self.__m_board.m_get_places(),
            )
        except Exception:
            return False
        finally:
            pass

    def __m_start_trial(self) -> bool:
        """Score the edited network in the background."""
        try:
            editor = self.__m_board.m_get_editor()
            if editor is None or self.__m_row is None:
                return False
            edited = pickle.loads(pickle.dumps(editor.m_get_genome()))
            self.__m_try.configure(state="disabled", text="Scoring\u2026")
            folder = Path(self.__m_row["folder"])
            original = self.__m_original or EvolutionRunFolder(folder).m_read_genome()
            return self.__m_trial.m_start(edited, original, folder)
        except Exception:
            return False
        finally:
            pass
