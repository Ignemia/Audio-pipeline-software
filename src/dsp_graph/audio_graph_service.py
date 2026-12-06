"""Audio graph service."""

import threading

from src.dsp_core import (
    AudioNode,
    ServiceResult,
    StatusCode,
)
from src.dsp_graph.compiled_execution_plan import CompiledExecutionPlan
from src.dsp_graph.graph_constants import GraphConstants, GraphJsonKeys
from src.dsp_graph.graph_edge import GraphEdge
from src.dsp_graph.input_port_role import InputPortRole


class AudioGraphService:
    """Manages audio node topology, transactional cycle rejection, and Kahn's compilation."""

    def __init__(self) -> None:
        self._lock: threading.RLock = threading.RLock()
        self._nodes: dict[str, AudioNode] = {}
        self._edges: list[GraphEdge] = []
        self._revision: int = 0
        self._compiled_plan: CompiledExecutionPlan = CompiledExecutionPlan(
            version=0,
            ordered_nodes=(),
            ordered_ids=(),
            inputs_by_node={},
            reachable_ids=frozenset(),
            has_complete_path=False,
        )

    def register_node(self, node: AudioNode) -> ServiceResult[bool]:
        """Register a unique AudioNode instance in the graph."""
        with self._lock:
            node_id = node.m_get_node_id()
            if node_id in self._nodes:
                return ServiceResult.s_Err(
                    f"{GraphConstants.MSG_NODE_EXISTS}: '{node_id}'",
                    code=StatusCode.INVALID_PARAMETER,
                    data=False,
                )
            if len(self._nodes) >= GraphConstants.MAX_NODES:
                return ServiceResult.s_Err(
                    GraphConstants.MSG_MAX_NODES,
                    code=StatusCode.INVALID_PARAMETER,
                    data=False,
                )
            self._nodes[node_id] = node
            self._compile_locked(self._edges)
            return ServiceResult.s_Ok(True, GraphConstants.MSG_NODE_REGISTERED)

    def remove_node(self, node_id: str) -> ServiceResult[bool]:
        """Remove a node and any edges attached to it, recompiling the active plan."""
        with self._lock:
            if node_id not in self._nodes:
                return ServiceResult.s_Err(
                    f"{GraphConstants.MSG_NODE_NOT_FOUND}: '{node_id}'",
                    code=StatusCode.INVALID_PARAMETER,
                    data=False,
                )
            del self._nodes[node_id]
            remaining = [
                e
                for e in self._edges
                if e.get_source_id() != node_id and e.get_target_id() != node_id
            ]
            self._edges = remaining
            self._compile_locked(self._edges)
            return ServiceResult.s_Ok(True, GraphConstants.MSG_NODE_REMOVED)

    def get_node(self, node_id: str) -> ServiceResult[AudioNode]:
        """Look up a registered AudioNode by ID."""
        with self._lock:
            node = self._nodes.get(node_id)
            if node is None:
                return ServiceResult.s_Err(
                    f"{GraphConstants.MSG_NODE_NOT_FOUND}: '{node_id}'",
                    code=StatusCode.INVALID_PARAMETER,
                )
            return ServiceResult.s_Ok(node)

    def get_all_nodes(self) -> list[AudioNode]:
        """Return shallow list of all registered AudioNode instances."""
        with self._lock:
            return list(self._nodes.values())

    def get_edges(self) -> list[GraphEdge]:
        """Return shallow copy of active directed edges."""
        with self._lock:
            return list(self._edges)

    def get_active_plan(self) -> CompiledExecutionPlan:
        """Lock-free atomic read of the current frozen execution plan."""
        return self._compiled_plan

    def add_edge(self, edge: GraphEdge) -> ServiceResult[CompiledExecutionPlan]:
        """Add one edge transactionally; rolls back if it introduces a cycle."""
        with self._lock:
            candidate = list(self._edges)
            if edge not in candidate:
                candidate.append(edge)
            return self.replace_edges(candidate)

    def remove_edge(
        self,
        source_id: str,
        target_id: str,
        target_port: InputPortRole = InputPortRole.MAIN,
    ) -> ServiceResult[CompiledExecutionPlan]:
        """Remove matching edge and recompile topology."""
        with self._lock:
            target_edge = GraphEdge(
                source_id=source_id, target_id=target_id, target_port=target_port
            )
            candidate = [e for e in self._edges if e != target_edge]
            return self.replace_edges(candidate)

    def replace_edges(
        self,
        candidate_edges: list[GraphEdge],
    ) -> ServiceResult[CompiledExecutionPlan]:
        """Validate endpoints, reject cycles via Kahn's sort, and atomically swap active plan."""
        with self._lock:
            if len(candidate_edges) > GraphConstants.MAX_EDGES:
                return ServiceResult.s_Err(
                    GraphConstants.MSG_MAX_EDGES,
                    code=StatusCode.INVALID_PARAMETER,
                )

            # Deduplicate while preserving insertion order
            unique_edges: list[GraphEdge] = list(dict.fromkeys(candidate_edges))
            for edge in unique_edges:
                src = edge.get_source_id()
                dst = edge.get_target_id()
                if src not in self._nodes or dst not in self._nodes:
                    return ServiceResult.s_Err(
                        f"{GraphConstants.MSG_NODE_NOT_FOUND}: '{src}' -> '{dst}'",
                        code=StatusCode.INVALID_PARAMETER,
                    )
                if src == dst:
                    return ServiceResult.s_Err(
                        f"{GraphConstants.MSG_SELF_LOOP}: '{src}'",
                        code=StatusCode.INVALID_PARAMETER,
                    )

            compile_res = self._compile_locked(unique_edges)
            if compile_res.m_is_err():
                return compile_res

            self._edges = unique_edges
            return compile_res

    def has_cycle(self, candidate_edges: list[GraphEdge]) -> bool:
        """Return True if candidate_edges would introduce any directed cycle."""
        with self._lock:
            order_res = self._kahn_sort(candidate_edges)
            return order_res is None

    def compile_plan(self) -> ServiceResult[CompiledExecutionPlan]:
        """Recompile active edges into a fresh CompiledExecutionPlan snapshot."""
        with self._lock:
            return self._compile_locked(self._edges)

    def _kahn_sort(self, edges: list[GraphEdge]) -> list[str] | None:
        """Execute deterministic Kahn's topological sort O(V + E); returns None on cycle."""
        in_degree: dict[str, int] = dict.fromkeys(self._nodes, 0)
        adjacency: dict[str, list[str]] = {nid: [] for nid in self._nodes}

        for edge in edges:
            src = edge.get_source_id()
            dst = edge.get_target_id()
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

        if len(ordered) != len(self._nodes):
            return None
        return ordered

    def _find_active_nodes(
        self,
        edges: list[GraphEdge],
    ) -> tuple[frozenset[str], bool]:
        """Compute nodes lying on active paths feeding output (prunes disconnected orphans)."""
        if (
            GraphConstants.INPUT_NODE_ID not in self._nodes
            or GraphConstants.OUTPUT_NODE_ID not in self._nodes
        ):
            return (frozenset(self._nodes.keys()), bool(self._nodes))

        fwd: dict[str, list[str]] = {nid: [] for nid in self._nodes}
        rev: dict[str, list[str]] = {nid: [] for nid in self._nodes}
        for edge in edges:
            fwd[edge.get_source_id()].append(edge.get_target_id())
            rev[edge.get_target_id()].append(edge.get_source_id())

        # Forward reachability from main input
        from_input: set[str] = set()
        stack: list[str] = [GraphConstants.INPUT_NODE_ID]
        while stack:
            curr = stack.pop()
            if curr in from_input:
                continue
            from_input.add(curr)
            stack.extend(fwd[curr])

        has_complete = GraphConstants.OUTPUT_NODE_ID in from_input
        if not has_complete:
            return (frozenset(), False)

        # Backward reachability from output (includes auxiliary sources like anc_input feeding
        # active nodes)
        to_output: set[str] = set()
        rev_stack: list[str] = [GraphConstants.OUTPUT_NODE_ID]
        while rev_stack:
            curr = rev_stack.pop()
            if curr in to_output:
                continue
            to_output.add(curr)
            rev_stack.extend(rev[curr])

        return (frozenset(to_output), True)

    def _compile_locked(self, edges: list[GraphEdge]) -> ServiceResult[CompiledExecutionPlan]:
        """Run Kahn's sort + active path pruning and atomically publish new plan snapshot."""
        ordered_all = self._kahn_sort(edges)
        if ordered_all is None:
            return ServiceResult.s_Err(
                GraphConstants.MSG_CYCLE_DETECTED,
                code=StatusCode.INVALID_PARAMETER,
            )

        reachable, has_complete = self._find_active_nodes(edges)
        active_ids = tuple(nid for nid in ordered_all if nid in reachable)
        active_nodes = tuple(self._nodes[nid] for nid in active_ids)

        inputs_by_node: dict[str, list[GraphEdge]] = {}
        for edge in edges:
            if edge.get_source_id() in reachable and edge.get_target_id() in reachable:
                inputs_by_node.setdefault(edge.get_target_id(), []).append(edge)

        frozen_inputs = {k: tuple(v) for k, v in inputs_by_node.items()}
        self._revision += 1
        plan = CompiledExecutionPlan(
            version=self._revision,
            ordered_nodes=active_nodes,
            ordered_ids=active_ids,
            inputs_by_node=frozen_inputs,
            reachable_ids=reachable,
            has_complete_path=has_complete,
        )
        # Atomic reference swap visible lock-free to DSP worker
        self._compiled_plan = plan
        return ServiceResult.s_Ok(plan, GraphConstants.MSG_PLAN_COMPILED)

    def to_topology_dict(self) -> dict[str, object]:
        """Serialize full graph nodes, edges, and compiled order for REST inspection."""
        with self._lock:
            return {
                GraphJsonKeys.VERSION: self._compiled_plan.get_version(),
                GraphJsonKeys.NODES: [
                    {
                        "node_id": n.m_get_node_id(),
                        "name": n.m_get_name(),
                        "enabled": n.m_is_enabled(),
                        "mode": n.m_get_config_mode().value,
                        GraphJsonKeys.IMPLEMENTATION_STATUS: n.m_get_implementation_status().value,
                        GraphJsonKeys.IS_IMPLEMENTED: n.m_is_implemented(),
                        "params": n.m_get_all_parameters(),
                    }
                    for n in self._nodes.values()
                ],
                GraphJsonKeys.EDGES: [e.to_dict() for e in self._edges],
                GraphJsonKeys.ORDERED_IDS: list(self._compiled_plan.get_ordered_ids()),
            }
