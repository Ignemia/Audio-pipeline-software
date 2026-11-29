"""Directed Acyclic Graph (DAG) controller with Kahn's topological sort and cycle guard."""

from enum import Enum
import threading

from src.dsp.base import AudioNode, ServiceResult, StatusCode


class InputPortRole(Enum):
    """Named input terminal roles supporting single-input and 2-input ANC nodes."""

    MAIN = "main"
    ANC_REF = "anc"


class GraphConstants:
    """Topology identifiers, limits, and diagnostic strings."""

    INPUT_NODE_ID: str = "input"
    OUTPUT_NODE_ID: str = "output"
    MAX_NODES: int = 64
    MAX_EDGES: int = 128
    MSG_NODE_REGISTERED: str = "Node registered in audio graph"
    MSG_NODE_REMOVED: str = "Node removed from audio graph"
    MSG_NODE_EXISTS: str = "Node ID already exists in audio graph"
    MSG_NODE_NOT_FOUND: str = "Node ID not found in audio graph"
    MSG_MAX_NODES: str = "Maximum graph node capacity reached"
    MSG_MAX_EDGES: str = "Maximum graph edge capacity reached"
    MSG_SELF_LOOP: str = "Self-loop edge is forbidden in DAG"
    MSG_CYCLE_DETECTED: str = "Feedback cycle rejected; previous valid topology preserved"
    MSG_PLAN_COMPILED: str = "Audio DAG compiled cleanly"


class GraphJsonKeys:
    """Canonical dictionary keys for graph edge and topology serialization."""

    SOURCE_ID: str = "source_id"
    TARGET_ID: str = "target_id"
    TARGET_PORT: str = "target_port"
    FROM_NODE: str = "fromNode"
    TO_NODE: str = "toNode"
    TO_PIN: str = "toPin"
    PIN_ANC: str = "pin-in-anc"
    NODE_DOM_PREFIX: str = "node-"
    NODES: str = "nodes"
    EDGES: str = "edges"
    ORDERED_IDS: str = "ordered_ids"
    VERSION: str = "version"
    IMPLEMENTATION_STATUS: str = "implementation_status"
    IS_IMPLEMENTED: str = "is_implemented"


class GraphEdge:
    """Immutable directed edge connecting a source node output to a target node input port."""

    def __init__(
        self,
        source_id: str,
        target_id: str,
        target_port: InputPortRole = InputPortRole.MAIN,
    ) -> None:
        self._source_id: str = source_id
        self._target_id: str = target_id
        self._target_port: InputPortRole = target_port

    def get_source_id(self) -> str:
        """Return upstream source node ID."""
        return self._source_id

    def get_target_id(self) -> str:
        """Return downstream target node ID."""
        return self._target_id

    def get_target_port(self) -> InputPortRole:
        """Return input port role (MAIN or ANC_REF)."""
        return self._target_port

    @classmethod
    def normalize_node_id(cls, raw_id: str) -> str:
        """Normalize mockup DOM IDs (e.g. 'node-anc-input' -> 'anc_input', 'node-gate' -> 'gate')."""
        cleaned = raw_id.strip()
        if cleaned.startswith(GraphJsonKeys.NODE_DOM_PREFIX):
            cleaned = cleaned[len(GraphJsonKeys.NODE_DOM_PREFIX) :]
        return cleaned.replace("-", "_")

    @classmethod
    def from_dict(cls, data: dict[str, object]) -> ServiceResult["GraphEdge"]:
        """Parse either canonical API keys or mockup graphEdges keys into a GraphEdge."""
        raw_src = data.get(GraphJsonKeys.SOURCE_ID) or data.get(GraphJsonKeys.FROM_NODE)
        raw_dst = data.get(GraphJsonKeys.TARGET_ID) or data.get(GraphJsonKeys.TO_NODE)
        if not isinstance(raw_src, str) or not isinstance(raw_dst, str) or not raw_src or not raw_dst:
            return ServiceResult.err(
                "Edge requires non-empty source and target node IDs",
                code=StatusCode.INVALID_PARAMETER,
            )

        raw_port = str(data.get(GraphJsonKeys.TARGET_PORT, "")).lower()
        raw_pin = str(data.get(GraphJsonKeys.TO_PIN, "")).lower()
        port = (
            InputPortRole.ANC_REF
            if raw_port == InputPortRole.ANC_REF.value or raw_pin == GraphJsonKeys.PIN_ANC
            else InputPortRole.MAIN
        )
        return ServiceResult.ok(
            cls(
                source_id=cls.normalize_node_id(raw_src),
                target_id=cls.normalize_node_id(raw_dst),
                target_port=port,
            )
        )

    def to_dict(self) -> dict[str, str]:
        """Serialize edge to canonical JSON dictionary."""
        return {
            GraphJsonKeys.SOURCE_ID: self._source_id,
            GraphJsonKeys.TARGET_ID: self._target_id,
            GraphJsonKeys.TARGET_PORT: self._target_port.value,
        }

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, GraphEdge):
            return False
        return (
            self._source_id == other._source_id
            and self._target_id == other._target_id
            and self._target_port == other._target_port
        )

    def __hash__(self) -> int:
        return hash((self._source_id, self._target_id, self._target_port))


class CompiledExecutionPlan:
    """Frozen immutable topological execution plan safe for lock-free DSP worker reads."""

    def __init__(
        self,
        version: int,
        ordered_nodes: tuple[AudioNode, ...],
        ordered_ids: tuple[str, ...],
        inputs_by_node: dict[str, tuple[GraphEdge, ...]],
        reachable_ids: frozenset[str],
        has_complete_path: bool,
    ) -> None:
        self._version: int = version
        self._ordered_nodes: tuple[AudioNode, ...] = ordered_nodes
        self._ordered_ids: tuple[str, ...] = ordered_ids
        self._inputs_by_node: dict[str, tuple[GraphEdge, ...]] = inputs_by_node
        self._reachable_ids: frozenset[str] = reachable_ids
        self._has_complete_path: bool = has_complete_path

    def get_version(self) -> int:
        """Return monotonic compilation revision number."""
        return self._version

    def get_ordered_nodes(self) -> tuple[AudioNode, ...]:
        """Return active AudioNode instances in topological execution order."""
        return self._ordered_nodes

    def get_ordered_ids(self) -> tuple[str, ...]:
        """Return active node IDs in topological execution order."""
        return self._ordered_ids

    def get_inputs_for_node(self, node_id: str) -> tuple[GraphEdge, ...]:
        """Return incoming edges targeting node_id."""
        return self._inputs_by_node.get(node_id, ())

    def is_reachable(self, node_id: str) -> bool:
        """Return True if node_id participates in an active input -> output path."""
        return node_id in self._reachable_ids

    def has_complete_path(self) -> bool:
        """Return True when input connects to output along at least one valid path."""
        return self._has_complete_path

    def get_subchain(self, selected_ids: tuple[str, ...]) -> tuple[AudioNode, ...]:
        """Return selected nodes filtered in canonical topological graph order."""
        selected_set = set(selected_ids)
        return tuple(n for n in self._ordered_nodes if n.get_node_id() in selected_set)

    def to_dict(self) -> dict[str, object]:
        """Serialize active execution order metadata."""
        return {
            GraphJsonKeys.VERSION: self._version,
            GraphJsonKeys.ORDERED_IDS: list(self._ordered_ids),
        }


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
            node_id = node.get_node_id()
            if node_id in self._nodes:
                return ServiceResult.err(
                    f"{GraphConstants.MSG_NODE_EXISTS}: '{node_id}'",
                    code=StatusCode.INVALID_PARAMETER,
                    data=False,
                )
            if len(self._nodes) >= GraphConstants.MAX_NODES:
                return ServiceResult.err(
                    GraphConstants.MSG_MAX_NODES,
                    code=StatusCode.INVALID_PARAMETER,
                    data=False,
                )
            self._nodes[node_id] = node
            self._compile_locked(self._edges)
            return ServiceResult.ok(True, GraphConstants.MSG_NODE_REGISTERED)

    def remove_node(self, node_id: str) -> ServiceResult[bool]:
        """Remove a node and any edges attached to it, recompiling the active plan."""
        with self._lock:
            if node_id not in self._nodes:
                return ServiceResult.err(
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
            return ServiceResult.ok(True, GraphConstants.MSG_NODE_REMOVED)

    def get_node(self, node_id: str) -> ServiceResult[AudioNode]:
        """Look up a registered AudioNode by ID."""
        with self._lock:
            node = self._nodes.get(node_id)
            if node is None:
                return ServiceResult.err(
                    f"{GraphConstants.MSG_NODE_NOT_FOUND}: '{node_id}'",
                    code=StatusCode.INVALID_PARAMETER,
                )
            return ServiceResult.ok(node)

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
            target_edge = GraphEdge(source_id=source_id, target_id=target_id, target_port=target_port)
            candidate = [e for e in self._edges if e != target_edge]
            return self.replace_edges(candidate)

    def replace_edges(
        self,
        candidate_edges: list[GraphEdge],
    ) -> ServiceResult[CompiledExecutionPlan]:
        """Validate endpoints, reject cycles via Kahn's sort, and atomically swap active plan."""
        with self._lock:
            if len(candidate_edges) > GraphConstants.MAX_EDGES:
                return ServiceResult.err(
                    GraphConstants.MSG_MAX_EDGES,
                    code=StatusCode.INVALID_PARAMETER,
                )

            # Deduplicate while preserving insertion order
            unique_edges: list[GraphEdge] = list(dict.fromkeys(candidate_edges))
            for edge in unique_edges:
                src = edge.get_source_id()
                dst = edge.get_target_id()
                if src not in self._nodes or dst not in self._nodes:
                    return ServiceResult.err(
                        f"{GraphConstants.MSG_NODE_NOT_FOUND}: '{src}' -> '{dst}'",
                        code=StatusCode.INVALID_PARAMETER,
                    )
                if src == dst:
                    return ServiceResult.err(
                        f"{GraphConstants.MSG_SELF_LOOP}: '{src}'",
                        code=StatusCode.INVALID_PARAMETER,
                    )

            compile_res = self._compile_locked(unique_edges)
            if compile_res.is_err():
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
        in_degree: dict[str, int] = {nid: 0 for nid in self._nodes}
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

        # Backward reachability from output (includes auxiliary sources like anc_input feeding active nodes)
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
            return ServiceResult.err(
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
        return ServiceResult.ok(plan, GraphConstants.MSG_PLAN_COMPILED)

    def to_topology_dict(self) -> dict[str, object]:
        """Serialize full graph nodes, edges, and compiled order for REST inspection."""
        with self._lock:
            return {
                GraphJsonKeys.VERSION: self._compiled_plan.get_version(),
                GraphJsonKeys.NODES: [
                    {
                        "node_id": n.get_node_id(),
                        "name": n.get_name(),
                        "enabled": n.is_enabled(),
                        "mode": n.get_config_mode().value,
                        GraphJsonKeys.IMPLEMENTATION_STATUS: n.get_implementation_status().value,
                        GraphJsonKeys.IS_IMPLEMENTED: n.is_implemented(),
                        "params": n.get_all_parameters(),
                    }
                    for n in self._nodes.values()
                ],
                GraphJsonKeys.EDGES: [e.to_dict() for e in self._edges],
                GraphJsonKeys.ORDERED_IDS: list(self._compiled_plan.get_ordered_ids()),
            }


__all__ = [
    "InputPortRole",
    "GraphConstants",
    "GraphJsonKeys",
    "GraphEdge",
    "CompiledExecutionPlan",
    "AudioGraphService",
]
