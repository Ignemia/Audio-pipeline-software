"""Collects the boxes and arrows of one function's flowchart."""

from tools.docs_extractor.enums import CfgNodeKind
from tools.docs_extractor.extractor_constants import ExtractorConstants


class CfgGraph:
    """A growing flowchart: numbered boxes, and at most one arrow between two of them."""

    # The label of an open end that has nothing to say; the arrow that closes it names itself
    NEXT: str = "next"

    def __init__(self) -> None:
        """Start without boxes and arrows."""
        try:
            self.__m_nodes: list[list[object]] = []
            self.__m_labels: dict[tuple[int, int], list[str]] = {}
        except Exception:
            raise
        finally:
            pass

    def m_add_node(self, kind: CfgNodeKind, label: str) -> int:
        """Add a box and return its number."""
        try:
            node_id = len(self.__m_nodes)
            clean = label.replace("\n", " ").strip()[: ExtractorConstants.MAX_LABEL_CHARS]
            self.__m_nodes.append([node_id, kind, clean])
            return node_id
        except Exception:
            raise
        finally:
            pass

    def m_connect(self, ends: list[tuple[int, str]], target: int, plain_label: str) -> bool:
        """Lead each open end to the target with its own label, or plain_label if it has none."""
        try:
            for source, own_label in ends:
                label = plain_label if own_label == self.NEXT else own_label
                labels = self.__m_labels.setdefault((source, target), [])
                if label not in labels:
                    labels.append(label)
            return bool(ends)
        except Exception:
            raise
        finally:
            pass

    def m_to_dict(self, function_name: str) -> dict[str, object]:
        """Return the flowchart with nodes [id, kind, label] and edges [src, dst, label]."""
        try:
            return {
                "fn": function_name,
                "nodes": self.__m_nodes,
                "edges": [
                    [source, target, " / ".join(labels)]
                    for (source, target), labels in self.__m_labels.items()
                ],
            }
        except Exception:
            raise
        finally:
            pass
