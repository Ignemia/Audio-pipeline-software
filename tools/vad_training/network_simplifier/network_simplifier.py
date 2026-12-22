"""Takes the least useful connections and neurons out of a trained network."""

from typing import Any

from src.dsp_nodes.formant_vad import FormantVadConstants as N


class NetworkSimplifier:
    """Works on the network itself. Every output in use keeps a link, one hidden neuron stays."""

    @staticmethod
    def s_Cut(genome: Any, share: float) -> int:
        """Remove this share of all links, weakest first, then neurons nobody hears any more.

        Links into the speech output stay. Returns how many links are gone.
        """
        try:
            links, before = genome.connections, len(genome.connections)
            for ends in [ends for ends, link in links.items() if not link.enabled]:
                if sum(known[1] == ends[1] for known in links) > 1:
                    del links[ends]
            inputs: dict[int, int] = {}
            for _, target in links:
                inputs[target] = inputs.get(target, 0) + 1
            wanted = round(share * len(links))
            for ends in sorted(links, key=lambda ends: abs(links[ends].weight)):
                if wanted <= 0:
                    break
                if ends[1] == 0 or (ends[1] < N.OUTPUT_COUNT and inputs[ends[1]] < 2):
                    continue
                del links[ends]
                inputs[ends[1]] -= 1
                wanted -= 1
            NetworkSimplifier.s_DropUnheard(genome)
            return before - len(genome.connections)
        except Exception as exc:
            raise ValueError(f"network cannot be simplified: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_DropUnheard(genome: Any) -> int:
        """Remove hidden neurons without a link to another neuron; returns how many."""
        try:
            count = 0
            while True:
                hidden = {key for key in genome.nodes if key >= N.OUTPUT_COUNT}
                heard = {source for (source, target), link in genome.connections.items()
                         if source != target and link.enabled}
                silent = sorted(hidden - heard)[: max(0, len(hidden) - 1)]
                if not silent or not NetworkSimplifier.s_Drop(genome, set(silent)):
                    return count
                count += len(silent)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Drop(genome: Any, keys: set[int]) -> bool:
        """Remove neurons with their links; False (nothing changed) when an output would starve."""
        try:
            left = {ends for ends in genome.connections if not keys & set(ends)}
            driven = {ends[1] for ends in genome.connections if ends[1] < N.OUTPUT_COUNT}
            if not driven <= {ends[1] for ends in left}:
                return False
            for ends in set(genome.connections) - left:
                del genome.connections[ends]
            plan = dict(getattr(genome, "layer_plan", None) or {})
            for key in keys:
                genome.nodes.pop(key, None)
                plan.pop(key, None)
            places = sorted(set(plan.values()))
            genome.layer_plan = {key: places.index(place) for key, place in plan.items()}
            return True
        except Exception:
            raise
        finally:
            pass
