"""The fields of the selected neuron or link in the Design tab."""

from collections.abc import Callable
from typing import Any

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.vad_training.genome_editor import GenomeEditor
from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.network_canvas.utils import HOP_MS, Network_Names
from tools.vad_training.torch_module_host import TorchModuleHost
from tools.vad_training.value_slider import ValueSlider


class DesignInspector:
    """Shows only what fits the selection and reports changes; it edits nothing itself."""

    def __init__(
        self,
        parent: Any,
        on_weight: Callable[[float], Any],
        on_node: Callable[[float, float], Any],
        on_split: Callable[[], Any],
        on_remove: Callable[[], Any],
    ) -> None:
        """Build every field; m_show arranges them."""
        try:
            ui: Any = TorchModuleHost().m_require("customtkinter")
            self.__m_what: Any = ui.CTkLabel(
                parent, text="Nothing selected.", font=T.s_Font(12), text_color=T.MUTED,
                justify="left", anchor="w", wraplength=264,
            )
            self.__m_what.pack(fill="x")
            weight, bias = GenomeEditor.WEIGHT_LIMIT, GenomeEditor.BIAS_LIMIT
            self.__m_weight: ValueSlider = ValueSlider(
                parent, "Strength", -weight, weight, on_weight
            )
            self.__m_bias: ValueSlider = ValueSlider(
                parent, "Bias (how easily it fires)", -bias, bias, lambda _: self.__m_report()
            )
            self.__m_memory: ValueSlider = ValueSlider(
                parent, "Memory in ms", HOP_MS, HOP_MS * GenomeEditor.MEMORY_LIMIT,
                lambda _: self.__m_report(),
            )
            self.__m_on_node: Callable[[float, float], Any] = on_node
            look = {"height": 32, "corner_radius": 8, "font": T.s_Font(12), "fg_color": T.RAISED,
                    "hover_color": T.BORDER}
            self.__m_split: Any = ui.CTkButton(
                parent, text="Insert a neuron here", command=on_split, **look
            )
            self.__m_remove: Any = ui.CTkButton(parent, text="Remove", command=on_remove, **look)
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize DesignInspector: {exc}") from exc
        finally:
            pass

    def m_show(self, genome: Any, item: tuple[int, ...] | None) -> tuple[int, ...] | None:
        """Show the fields for an item; returns it, or None when it no longer exists."""
        try:
            for widget in (self.__m_weight.m_frame, self.__m_bias.m_frame,
                           self.__m_memory.m_frame, self.__m_split, self.__m_remove):
                widget.pack_forget()
            link = genome.connections.get(item) if item is not None and len(item) == 2 else None
            if item is not None and link is not None and link.enabled:
                names = f"{self.s_Name(item[0])} \u2192 {self.s_Name(item[1])}"
                self.__m_what.configure(text=f"Link {names}")
                self.__m_weight.m_set(link.weight)
                self.__m_weight.m_frame.pack(fill="x", pady=(6, 0))
                self.__m_split.pack(fill="x", pady=(0, 6))
                self.__m_remove.pack(fill="x")
                return item
            if item is None or len(item) != 1 or (item[0] >= 0 and item[0] not in genome.nodes):
                self.__m_what.configure(text="Click a neuron or a link.")
                return None
            name = self.s_Name(item[0])
            self.__m_what.configure(text=name[0].upper() + name[1:])
            if item[0] >= 0:
                node = genome.nodes[item[0]]
                self.__m_bias.m_set(node.bias)
                self.__m_memory.m_set(HOP_MS * node.time_constant)
                self.__m_bias.m_frame.pack(fill="x", pady=(6, 0))
                self.__m_memory.m_frame.pack(fill="x")
                if item[0] >= N.OUTPUT_COUNT:
                    self.__m_remove.pack(fill="x")
            return item
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Name(key: int) -> str:
        """Return a readable name of a neuron."""
        try:
            bands, names = Network_Names(N.OUTPUT_COUNT)
            if key < 0:
                return bands[-key - 1]
            if key < N.OUTPUT_COUNT:
                return names[key]
            return "new neuron" if key >= GenomeEditor.NEW_NODE_FIRST else f"neuron {key}"
        except Exception:
            return "?"
        finally:
            pass

    def __m_report(self) -> bool:
        """Hand over bias and memory (in 20 ms steps)."""
        try:
            self.__m_on_node(self.__m_bias.m_get(), self.__m_memory.m_get() / HOP_MS)
            return True
        except Exception:
            return False
        finally:
            pass
