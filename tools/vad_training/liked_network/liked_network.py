"""One network the user likes, as it is stored and sent to its runner."""

import hashlib
from typing import Any


class LikedNetwork:
    """The mark follows from the network itself, so liking the same one twice is one like."""

    def __init__(self, genome: Any, origin: str, folder: str = "") -> None:
        """Store the network, where it was seen (a text) and the folder of its run."""
        try:
            self.m_genome: Any = genome
            self.m_origin: str = origin
            self.m_folder: str = folder
            self.m_mark: str = self.s_Mark(genome)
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
            return hashlib.sha256(repr((nodes, links)).encode("utf-8")).hexdigest()[:16]
        except Exception as exc:
            raise ValueError(f"not a network: {exc}") from exc
        finally:
            pass
