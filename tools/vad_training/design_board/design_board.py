"""The drawing board: the network being designed, its toolbar and every change to it."""

from collections.abc import Callable
from typing import Any

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.vad_training.design_inspector import DesignInspector
from tools.vad_training.design_toolbar import DesignToolbar
from tools.vad_training.genome_editor import GenomeEditor
from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.network_canvas import NetworkCanvas
from tools.vad_training.network_canvas.utils import Network_From_Genome
from tools.vad_training.torch_module_host import TorchModuleHost


class DesignBoard:
    """Edits a copy of a network. The owner hears about changes and stores them."""

    EMPTY: str = (
        "Press \u201cNew design\u201d, open a saved one, or press \u201cModify network\u201d "
        "at a NEAT run"
    )

    def __init__(
        self, parent: Any, scale: float, on_new: Callable[[], Any],
        on_change: Callable[[bool], Any], on_say: Callable[[str, str], Any],
    ) -> None:
        """Build the board; the owner places m_frame.

        on_change hears True after an edit and False when only the picture changed; on_say gets a
        message and its colour.
        """
        try:
            ui: Any = TorchModuleHost().m_require("customtkinter")
            self.__m_on_change: Callable[[bool], Any] = on_change
            self.__m_on_say: Callable[[str, str], Any] = on_say
            self.__m_editor: GenomeEditor | None = None
            self.__m_inspector: DesignInspector | None = None
            self.__m_item: tuple[int, ...] | None = None
            self.m_frame: Any = ui.CTkFrame(
                parent, fg_color=T.PANEL, corner_radius=12, border_width=1, border_color=T.BORDER
            )
            self.__m_build(scale, on_new)
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize DesignBoard: {exc}") from exc
        finally:
            pass

    def __m_build(self, scale: float, on_new: Callable[[], Any]) -> bool:
        """Toolbar above the drawing."""
        try:
            panel = self.m_frame
            panel.grid_columnconfigure(0, weight=1)
            panel.grid_rowconfigure(1, weight=1)
            self.__m_canvas: NetworkCanvas = NetworkCanvas(panel, scale)
            self.__m_tools: DesignToolbar = DesignToolbar(panel, {
                DesignToolbar.NEW: on_new, "Undo": self.__m_undo, "Redo": self.__m_redo,
                "Add neuron": self.m_add_neuron, "Add layer": self.__m_add_layer,
                "Tidy up": self.__m_tidy, "Start over": self.__m_start_over,
            }, self.__m_set_moving)
            self.__m_tools.m_frame.grid(row=0, column=0, sticky="ew", padx=14, pady=(12, 6))
            self.__m_canvas.m_editable = True
            self.__m_canvas.m_on_moved = lambda: self.__m_on_change(False)
            self.__m_canvas.m_on_pick = self.__m_pick
            self.__m_canvas.m_on_connect = self.__m_connect
            self.__m_canvas.m_widget.grid(row=1, column=0, sticky="nsew", padx=2, pady=(0, 10))
            self.__m_canvas.m_widget.configure(takefocus=True)
            for keys, action in (("<Delete>", self.m_remove), ("<Control-z>", self.__m_undo),
                                 ("<Control-y>", self.__m_redo)):
                self.__m_canvas.m_widget.bind(keys, lambda _, run=action: run())
            return True
        except Exception:
            raise
        finally:
            pass

    def m_inspect(self, area: Any) -> bool:
        """Put the fields for the selected neuron or link into an area."""
        try:
            self.__m_inspector = DesignInspector(
                area, self.__m_set_weight, self.__m_set_node, self.__m_split_link, self.m_remove
            )
            return True
        except Exception:
            raise
        finally:
            pass

    def m_load(self, genome: Any, places: dict[int, tuple[float, float]]) -> bool:
        """Edit a copy of a network, drawn where it was left."""
        try:
            self.__m_editor, self.__m_item = GenomeEditor(genome), None
            self.__m_canvas.m_set_places(places)
            self.__m_canvas.m_select(None)
            return self.m_update()
        except Exception:
            raise
        finally:
            pass

    def m_get_editor(self) -> GenomeEditor | None:
        """Return the network with its checks, None on an empty board."""
        try:
            return self.__m_editor
        except Exception:
            return None
        finally:
            pass

    def m_get_places(self) -> dict[int, tuple[float, float]]:
        """Return where the neurons are drawn, as shares of the width and height."""
        try:
            return self.__m_canvas.m_get_places()
        except Exception:
            return {}
        finally:
            pass

    def m_update(self) -> bool:
        """Redraw the network and the fields of the selected part."""
        try:
            editor = self.__m_editor
            self.__m_tools.m_enable(editor is not None)
            if editor is None:
                return self.__m_canvas.m_show(None, self.EMPTY)
            checked, genome = editor.m_check(), editor.m_get_genome()
            self.__m_tools.m_say_size(checked.m_get_message(), checked.m_is_ok())
            self.__m_canvas.m_show(Network_From_Genome(genome))
            if self.__m_inspector is not None:
                self.__m_item = self.__m_inspector.m_show(genome, self.__m_item)
            self.__m_on_change(False)
            return True
        except Exception as exc:
            return bool(self.__m_on_say(str(exc), T.DANGER))
        finally:
            pass

    def __m_set_moving(self, on: bool) -> bool:
        """Dragging moves neurons (True) or connects them."""
        try:
            self.__m_canvas.m_moving = on
            return on
        except Exception:
            return False
        finally:
            pass

    def __m_apply(self, result: Any) -> bool:
        """Show the outcome of an edit; a refused edit gives its reason."""
        try:
            if result.m_is_err():
                self.__m_on_say(result.m_get_message(), T.WARNING)
            else:
                self.__m_on_say("", T.MUTED)
                self.__m_on_change(True)
            return self.m_update()
        except Exception:
            return False
        finally:
            pass

    def __m_pick(self, item: tuple[int, ...] | None) -> bool:
        """Something was clicked in the drawing."""
        try:
            self.__m_canvas.m_widget.focus_set()
            if self.__m_editor is None or self.__m_inspector is None:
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

    def __m_set_weight(self, value: float, strength: str) -> bool:
        """One of the strength sliders was released."""
        try:
            if self.__m_editor is None or self.__m_item is None or len(self.__m_item) != 2:
                return False
            return self.__m_apply(
                self.__m_editor.m_set_weight(*self.__m_item, value, strength)
            )
        except Exception:
            return False
        finally:
            pass

    def __m_set_node(self, bias: float, memory: float, opened: float | None) -> bool:
        """Bias or memory was changed, or how open the reset gate is."""
        try:
            if self.__m_editor is None or self.__m_item is None:
                return False
            return self.__m_apply(
                self.__m_editor.m_set_node(self.__m_item[0], bias, memory, opened)
            )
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

    def m_remove(self) -> bool:
        """Remove the selected neuron or link."""
        try:
            if self.__m_editor is None or self.__m_item is None:
                return False
            return self.__m_apply(self.__m_editor.m_remove(self.__m_item))
        except Exception:
            return False
        finally:
            pass

    def m_add_neuron(self) -> bool:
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
            return self.__m_editor is not None and self.__m_editor.m_undo() and self.m_update()
        except Exception:
            return False
        finally:
            pass

    def __m_redo(self) -> bool:
        """One step forward."""
        try:
            return self.__m_editor is not None and self.__m_editor.m_redo() and self.m_update()
        except Exception:
            return False
        finally:
            pass

    def __m_tidy(self) -> bool:
        """Put moved neurons back into the automatic layout."""
        try:
            self.__m_canvas.m_forget_places()
            return bool(self.__m_on_change(False))
        except Exception:
            return False
        finally:
            pass

    def __m_start_over(self) -> bool:
        """Undo everything; Redo brings it back."""
        try:
            while self.__m_editor is not None and self.__m_editor.m_undo():
                pass
            return self.m_update()
        except Exception:
            return False
        finally:
            pass
