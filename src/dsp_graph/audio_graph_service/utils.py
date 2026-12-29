"""Topological sort and reachability helpers scoped to AudioGraphService."""

from src.dsp_core import AudioNode
from src.dsp_graph.graph_constants import GraphConstants
from src.dsp_graph.graph_edge import GraphEdge


def Graph_Kahn_Sort(
    nodes: dict[str, AudioNode],
    edges: list[GraphEdge],
) -> list[str] | None:
    """Execute deterministic Kahn's topological sort O(V + E).

    Returns None for edges that are no DAG over the nodes: a cycle, a self-loop or an unknown end.
    """
    try:
        in_degree: dict[str, int] = dict.fromkeys(nodes, 0)
        adjacency: dict[str, list[str]] = {nid: [] for nid in nodes}
        for edge in edges:
            src = edge.m_get_source_id()
            dst = edge.m_get_target_id()
            if src == dst or src not in in_degree or dst not in in_degree:
                return None
            adjacency[src].append(dst)
            in_degree[dst] += 1
        queue: list[str] = sorted([nid for nid, deg in in_degree.items() if deg == 0])
        ordered: list[str] = []
        while queue:
            curr = queue.pop(0)
            ordered.append(curr)
            for neighbor in sorted(adjacency[curr]):
                in_degree[neighbor] -= 1
                if in_degree[neighbor] == 0:
                    queue.append(neighbor)
            queue.sort()
        if len(ordered) != len(nodes):
            return None
        return ordered
    except Exception as exc:  # a programming error, not a wiring mistake
        raise RuntimeError("Graph_Kahn_Sort failed") from exc
    finally:
        pass


def Graph_Collect_Reachable(start_id: str, neighbours: dict[str, list[str]]) -> set[str]:
    """Return every node reachable from start_id (itself included) over the neighbour table."""
    try:
        reached: set[str] = set()
        stack: list[str] = [start_id]
        while stack:
            curr = stack.pop()
            if curr in reached:
                continue
            reached.add(curr)
            stack.extend(neighbours[curr])
        return reached
    except Exception as exc:
        raise RuntimeError("Graph_Collect_Reachable failed") from exc
    finally:
        pass


def Graph_Find_Active_Nodes(
    nodes: dict[str, AudioNode],
    edges: list[GraphEdge],
) -> tuple[frozenset[str], bool]:
    """Return (node ids on input -> output paths, whether such a path exists).

    Disconnected orphans are left out. Without both an input and an output node, every
    node counts as active.
    """
    try:
        if (
            GraphConstants.INPUT_NODE_ID not in nodes
            or GraphConstants.OUTPUT_NODE_ID not in nodes
        ):
            return (frozenset(nodes.keys()), bool(nodes))
        fwd: dict[str, list[str]] = {nid: [] for nid in nodes}
        rev: dict[str, list[str]] = {nid: [] for nid in nodes}
        for edge in edges:
            fwd[edge.m_get_source_id()].append(edge.m_get_target_id())
            rev[edge.m_get_target_id()].append(edge.m_get_source_id())
        from_input = Graph_Collect_Reachable(GraphConstants.INPUT_NODE_ID, fwd)
        if GraphConstants.OUTPUT_NODE_ID not in from_input:
            return (frozenset(), False)
        to_output = Graph_Collect_Reachable(GraphConstants.OUTPUT_NODE_ID, rev)
        return (frozenset(to_output), True)
    except Exception as exc:  # "no path" would compile cleanly and mute the output
        raise RuntimeError("Graph_Find_Active_Nodes failed") from exc
    finally:
        pass

