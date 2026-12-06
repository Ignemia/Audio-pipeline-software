"""Topological sort and reachability helpers scoped to AudioGraphService."""

from src.dsp_core import AudioNode
from src.dsp_graph.graph_constants import GraphConstants
from src.dsp_graph.graph_edge import GraphEdge


def Graph_Kahn_Sort(
    nodes: dict[str, AudioNode],
    edges: list[GraphEdge],
) -> list[str] | None:
    """Execute deterministic Kahn's topological sort O(V + E); returns None on cycle."""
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
    except Exception:
        return None
    finally:
        pass


def Graph_Find_Active_Nodes(
    nodes: dict[str, AudioNode],
    edges: list[GraphEdge],
) -> tuple[frozenset[str], bool]:
    """Compute nodes on active input -> output paths (prunes disconnected orphans)."""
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
        from_input: set[str] = set()
        stack: list[str] = [GraphConstants.INPUT_NODE_ID]
        while stack:
            curr = stack.pop()
            if curr in from_input:
                continue
            from_input.add(curr)
            stack.extend(fwd[curr])
        if GraphConstants.OUTPUT_NODE_ID not in from_input:
            return (frozenset(), False)
        to_output: set[str] = set()
        rev_stack: list[str] = [GraphConstants.OUTPUT_NODE_ID]
        while rev_stack:
            curr = rev_stack.pop()
            if curr in to_output:
                continue
            to_output.add(curr)
            rev_stack.extend(rev[curr])
        return (frozenset(to_output), True)
    except Exception:
        return (frozenset(), False)
    finally:
        pass

