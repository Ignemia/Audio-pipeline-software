"""One network the user likes, as it is stored and sent to its runner."""

import hashlib
from typing import Any

from tools.vad_training.gene_gates import GeneGates


class LikedNetwork:
    """The mark follows from the network itself, so liking the same one twice is one like."""

    m_only: str = ""  # the method it is meant for ("neat" or "hybrid"); empty: both

    def __init__(self, genome: Any, origin: str, folder: str = "", only: str = "") -> None:
        """Store the network, where it was seen (a text) and the folder of its run."""
        try:
            self.m_genome: Any = genome
            self.m_origin: str = origin
            self.m_folder: str = folder
            self.m_mark: str = self.s_Mark(genome)
            self.m_only = only
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize LikedNetwork: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Mark(genome: Any) -> str:
        """Return a short text that is the same only for the same neurons, links and values."""
        try:
            nodes = [(key, node.bias, getattr(node, "time_constant", 0.0))
                     for key, node in sorted(genome.nodes.items())]
            links = [(key, link.weight, link.enabled)
                     for key, link in sorted(genome.connections.items())]
            gates = [(key, *GeneGates.s_Of(link)) for key, link in sorted(
                genome.connections.items()) if any(GeneGates.s_Of(link))]
            if gates:  # without them the text stays the one from before gates existed
                nodes += [(key, GeneGates.s_Bias(node)) for key, node in sorted(
                    genome.nodes.items())]
            whole = (nodes, links, gates) if gates else (nodes, links)
            return hashlib.sha256(repr(whole).encode("utf-8")).hexdigest()[:16]
        except Exception as exc:
            raise ValueError(f"not a network: {exc}") from exc
        finally:
            pass
