"""The fields of the selected neuron or link in the Design tab."""

from collections.abc import Callable
from typing import Any

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.vad_training.gene_gates import GeneGates
from tools.vad_training.genome_editor import GenomeEditor
from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.network_canvas.utils import HOP_MS, Network_Names
from tools.vad_training.torch_module_host import TorchModuleHost
from tools.vad_training.value_slider import ValueSlider

SMALLEST_GATE: float = 0.05


class DesignInspector:
    """Shows only what fits the selection and reports changes; it edits nothing itself."""

    def __init__(
        self,
        parent: Any,
        on_weight: Callable[[float, str], Any],
        on_node: Callable[[float, float, float | None], Any],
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
                parent, "Strength", -weight, weight,
                lambda value: on_weight(value, GeneGates.VALUE),
            )
            self.__m_gates: dict[str, ValueSlider] = {
                name: ValueSlider(
                    parent, title, -weight, weight,
                    lambda value, name=name: on_weight(self.s_Rest(value), name),
                )
                for name, title in (
                    (GeneGates.HOLD, "To the hold gate (0: none)"),
                    (GeneGates.RESET, "To the reset gate (0: none)"),
                )
            }
            self.__m_open: ValueSlider = ValueSlider(
                parent, "Reset gate bias (high: hears its past)", -bias, bias,
                lambda _: self.__m_report(),
            )
            self.__m_opens: bool = False
            self.__m_bias: ValueSlider = ValueSlider(
                parent, "Bias (how easily it fires)", -bias, bias, lambda _: self.__m_report()
            )
            self.__m_memory: ValueSlider = ValueSlider(
                parent, "Memory in ms", HOP_MS, HOP_MS * GenomeEditor.MEMORY_LIMIT,
                lambda _: self.__m_report(),
            )
            self.__m_on_node: Callable[[float, float, float | None], Any] = on_node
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
                           self.__m_memory.m_frame, self.__m_split, self.__m_remove,
                           self.__m_open.m_frame,
                           *(slider.m_frame for slider in self.__m_gates.values())):
                widget.pack_forget()
            link = genome.connections.get(item) if item is not None and len(item) == 2 else None
            if item is not None and link is not None and link.enabled:
                names = f"{self.s_Name(item[0])} \u2192 {self.s_Name(item[1])}"
                self.__m_what.configure(text=f"Link {names}")
                self.__m_weight.m_set(link.weight)
                self.__m_weight.m_frame.pack(fill="x", pady=(6, 0))
                for slider, value in zip(
                    self.__m_gates.values(), GeneGates.s_Of(link), strict=True
                ):
                    slider.m_set(value)
                    slider.m_frame.pack(fill="x")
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
                self.__m_opens = item[0] in GeneGates.s_Neurons(genome)[1]
                if self.__m_opens:
                    self.__m_open.m_set(GeneGates.s_Bias(node))
                    self.__m_open.m_frame.pack(fill="x")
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

    @staticmethod
    def s_Rest(value: float) -> float:
        """Return a gate weight; the slider can hardly be put on exactly 0, which means none."""
        try:
            return 0.0 if abs(value) < SMALLEST_GATE else value
        except Exception:
            return 0.0
        finally:
            pass

    def __m_report(self) -> bool:
        """Hand over bias and memory (in 20 ms steps), and the bias of a reset gate."""
        try:
            opened = self.__m_open.m_get() if self.__m_opens else None
            self.__m_on_node(self.__m_bias.m_get(), self.__m_memory.m_get() / HOP_MS, opened)
            return True
        except Exception:
            return False
        finally:
            pass
