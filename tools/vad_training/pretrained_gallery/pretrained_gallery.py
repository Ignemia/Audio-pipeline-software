"""Shows the networks that a pretraining found and sent into the training, one at a time."""

from collections.abc import Callable
from typing import Any

from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.network_canvas import NetworkCanvas
from tools.vad_training.network_canvas.utils import Network_From_Genome
from tools.vad_training.population_evaluator.utils import Population_Size
from tools.vad_training.torch_module_host import TorchModuleHost


class PretrainedGallery:
    """Lies over the drawing board; the design on it stays as it is until one is opened."""

    def __init__(
        self, parent: Any, scale: float, on_edit: Callable[[dict[str, Any]], Any]
    ) -> None:
        """Build the panel; the owner places and removes m_frame."""
        try:
            ui: Any = TorchModuleHost().m_require("customtkinter")
            self.__m_ui: Any = ui
            self.__m_on_edit: Callable[[dict[str, Any]], Any] = on_edit
            self.__m_results: dict[str, Any] = {}
            self.m_shown: int = 0
            self.m_frame: Any = ui.CTkFrame(
                parent, fg_color=T.PANEL, corner_radius=12, border_width=1, border_color=T.ACCENT
            )
            self.m_frame.grid_columnconfigure(1, weight=1)
            self.m_frame.grid_rowconfigure(2, weight=1)
            self.__m_pick: Any = ui.CTkSegmentedButton(
                self.m_frame, values=["1"], command=lambda text: self.m_pick(int(text) - 1),
                font=T.s_Font(12), fg_color=T.RAISED, selected_color=T.ACCENT,
                selected_hover_color=T.ACCENT_LIGHT, unselected_color=T.RAISED,
            )
            self.__m_pick.grid(row=0, column=0, padx=(14, 10), pady=(12, 4))
            self.__m_title: Any = ui.CTkLabel(
                self.m_frame, text="", font=T.s_Font(14, True), text_color=T.TEXT, anchor="w"
            )
            self.__m_title.grid(row=0, column=1, sticky="ew", pady=(12, 4))
            look = {"height": 32, "corner_radius": 8, "font": T.s_Font(12), "width": 110}
            ui.CTkButton(
                self.m_frame, text="Edit this one", command=self.m_edit, fg_color=T.ACCENT,
                hover_color=T.ACCENT_LIGHT, **look,
            ).grid(row=0, column=2, padx=(8, 0), pady=(12, 4))
            ui.CTkButton(
                self.m_frame, text="Back to my design", command=self.m_close, fg_color=T.RAISED,
                hover_color=T.BORDER, **look,
            ).grid(row=0, column=3, padx=(8, 14), pady=(12, 4))
            self.__m_facts: Any = ui.CTkLabel(
                self.m_frame, text="", font=T.s_Font(12), text_color=T.MUTED, anchor="w",
                justify="left",
            )
            self.__m_facts.grid(row=1, column=0, columnspan=4, sticky="ew", padx=16)
            self.__m_canvas: NetworkCanvas = NetworkCanvas(self.m_frame, scale)
            self.__m_canvas.m_widget.grid(
                row=2, column=0, columnspan=4, sticky="nsew", padx=2, pady=(6, 10)
            )
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize PretrainedGallery: {exc}") from exc
        finally:
            pass

    def m_open(self, results: dict[str, Any]) -> bool:
        """Show what PretrainJob.m_results returned; False when there is nothing."""
        try:
            networks = results.get("networks") or []
            if not networks:
                return False
            self.__m_results = results
            self.__m_pick.configure(values=[str(number + 1) for number in range(len(networks))])
            self.__m_canvas.m_set_places(results["design"].get("places") or {})
            self.m_frame.grid(row=0, column=0, sticky="nsew")
            self.m_frame.lift()
            return self.m_pick(0)
        except Exception:
            return False
        finally:
            pass

    def m_pick(self, index: int) -> bool:
        """Show one of the networks."""
        try:
            networks = self.__m_results["networks"]
            genome, self.m_shown = networks[index], index
            self.__m_pick.set(str(index + 1))
            self.__m_title.configure(text=f"Pretrained network {index + 1} of {len(networks)}")
            size = Population_Size(genome)
            facts = f"{size['neurons']} hidden neurons, {size['links']} connections"
            start = self.__m_results.get("start")
            if genome.fitness is not None and start is not None:
                facts += f" \u00b7 error {-genome.fitness:.3f}, your design had {start:.3f}"
            facts += f"\n{self.__m_results['sent']}"
            self.__m_facts.configure(text=facts)
            return self.__m_canvas.m_show(Network_From_Genome(genome))
        except (IndexError, KeyError):
            return False
        finally:
            pass

    def m_edit(self) -> bool:
        """Put the shown network on the drawing board."""
        try:
            design = self.__m_results["design"]
            genome = self.__m_results["networks"][self.m_shown]
            self.m_close()
            return bool(self.__m_on_edit({
                "genome": genome, "original": design["genome"], "folder": design["folder"],
                "origin": f"pretrained network {self.m_shown + 1} ({design['origin']})",
                "places": design.get("places") or {},
            }))
        except (IndexError, KeyError):
            return False
        finally:
            pass

    def m_close(self) -> bool:
        """Show the drawing board again."""
        try:
            self.m_frame.grid_forget()
            return True
        except Exception:
            return False
        finally:
            pass
