"""Three networks that show what neurons cost."""

from types import SimpleNamespace
from typing import Any

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.vad_training.genome_editor import GenomeEditor
from tools.vad_training.network_canvas.utils import Network_From_Genome
from tools.vad_training.neuron_price import NeuronPrice


class ExampleNetworks:
    """Not trained, only wired: two layers in which every neuron has the same connections.

    The small and the huge one are always the same. The goldilocks one follows the settings: all
    its connections lie in the middle of the free areas.
    """

    SMALL: str = "Small network"
    IDEAL: str = "Goldilocks network"
    HUGE: str = "Huge network"
    INPUTS: int = 48  # the bands, and what they did within one lookback time
    TIMES: tuple[float, ...] = (50.0,)
    SMALL_SIZE: tuple[int, int, int, float] = (4, 4, 1, 20.0)
    IDEAL_SIZE: tuple[int, float] = (12, 20.0)  # neurons and how far they look back
    HUGE_SIZE: tuple[int, int, int, float] = (64, 48, 24, 200.0)
    WEIGHT: float = 0.6

    @staticmethod
    def s_All(price: NeuronPrice) -> dict[str, Any]:
        """Return the three genomes by title."""
        try:
            count, back = ExampleNetworks.IDEAL_SIZE
            middle = {}
            for kind in price.KINDS:
                least, free, _ = price.m_edges(kind)
                middle[kind] = max(least, round((least + free) / 2.0))
            return {
                ExampleNetworks.SMALL: ExampleNetworks.s_Wired(*ExampleNetworks.SMALL_SIZE),
                ExampleNetworks.IDEAL: ExampleNetworks.s_Wired(
                    count, int(middle["inputs"]), int(middle["neurons"]), back,
                    price.m_edges("outputs")[0] >= 1.0),
                ExampleNetworks.HUGE: ExampleNetworks.s_Wired(*ExampleNetworks.HUGE_SIZE),
            }
        except Exception as exc:
            raise ValueError(f"no example networks: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_View(genome: Any) -> dict[str, Any]:
        """Return its drawing without words: there is no room for them."""
        try:
            view = Network_From_Genome(genome, ExampleNetworks.TIMES)
            nodes = [{**node, "memory": None, "name": " "} for node in view["nodes"]
                     if not N.OPEN < node["id"] < N.OUTPUT_COUNT]
            return {**view, "nodes": nodes}
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Wired(
        neurons: int, inputs: int, others: int, back_ms: float, all_answer: bool = False
    ) -> Any:
        """Return a network with so many neurons, each with these connections.

        The first half reads the inputs and feeds the second, which gives the answer; all_answer:
        the first half does that too.
        """
        try:
            half = neurons // 2
            keys = [GenomeEditor.NEW_NODE_FIRST + place for place in range(2 * half)]
            steps = 1.0 + back_ms / NeuronPrice.HOP_MS
            nodes = {key: SimpleNamespace(key=key, bias=0.0, time_constant=1.0)
                     for key in range(N.OUTPUT_COUNT)}
            nodes.update({key: SimpleNamespace(key=key, bias=0.0, time_constant=steps)
                          for key in keys})
            ends = {(-1 - (place + step) % ExampleNetworks.INPUTS, key)
                    for place, key in enumerate(keys)
                    for step in range(min(inputs, ExampleNetworks.INPUTS))}
            ends |= {(keys[place], keys[half + (place + step) % half])
                     for place in range(half) for step in range(min(others, half))}
            ends |= {(key, N.OPEN) for key in (keys if all_answer else keys[half:])}
            return SimpleNamespace(key=0, nodes=nodes, connections={
                pair: SimpleNamespace(key=pair, enabled=True, weight=ExampleNetworks.WEIGHT
                                      if sum(pair) % 2 else -ExampleNetworks.WEIGHT)
                for pair in sorted(ends)})
        except Exception as exc:
            raise ValueError(f"no network can be wired: {exc}") from exc
        finally:
            pass
