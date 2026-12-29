"""Turns the nodes and wires of the audio graph into a frozen execution order."""

from collections.abc import Collection, Mapping

from src.dsp_core import AudioNode, DspLog, ServiceResult, StatusCode
from src.dsp_graph.compiled_execution_plan import CompiledExecutionPlan
from src.dsp_graph.enums import InputPortRole
from src.dsp_graph.filter_message import FilterMessage
from src.dsp_graph.graph_constants import GraphConstants
from src.dsp_graph.graph_edge import GraphEdge


class ExecutionPlanCompiler:
    """Topological sort, active-path search and wiring rules; keeps no state of its own."""

    @staticmethod
    def s_Compile(
        nodes: dict[str, AudioNode], edges: list[GraphEdge], version: int
    ) -> ServiceResult[CompiledExecutionPlan]:
        """Run Kahn's sort and keep the nodes on the active path; a cycle is an error."""
        try:
            ordered_all = ExecutionPlanCompiler.s_Sort(nodes, edges)
            if ordered_all is None:
                return ServiceResult.s_Err(
                    GraphConstants.MSG_CYCLE_DETECTED, code=StatusCode.INVALID_PARAMETER
                )
            reachable, has_complete = ExecutionPlanCompiler.s_FindActiveNodes(nodes, edges)
            active_ids = tuple(nid for nid in ordered_all if nid in reachable)
            plan = CompiledExecutionPlan(
                m_version=version,
                m_ordered_nodes=tuple(nodes[nid] for nid in active_ids),
                m_ordered_ids=active_ids,
                m_has_complete_path=has_complete,
                m_nodes_by_id=dict(nodes),
            )
            return ServiceResult.s_Ok(plan, GraphConstants.MSG_PLAN_COMPILED)
        except Exception as exc:
            DspLog.s_Error(GraphConstants.MSG_WIRING_FAILED, exc=exc)
            return ServiceResult.s_Err(GraphConstants.MSG_WIRING_FAILED)
        finally:
            pass

    @staticmethod
    def s_Sort(
        node_ids: Collection[str],
        edges: list[GraphEdge],
    ) -> list[str] | None:
        """Execute deterministic Kahn's topological sort O(V + E).

        Returns None for edges that are no DAG over the nodes: a cycle, a self-loop or an
        unknown end.
        """
        try:
            in_degree: dict[str, int] = dict.fromkeys(node_ids, 0)
            adjacency: dict[str, list[str]] = {nid: [] for nid in node_ids}
            for edge in edges:
                src = edge.m_source_id
                dst = edge.m_target_id
                if src == dst or src not in in_degree or dst not in in_degree:
                    return None
                adjacency[src].append(dst)
                in_degree[dst] += 1
            queue: list[str] = sorted(
                [node_id for node_id, degree in in_degree.items() if degree == 0]
            )
            ordered: list[str] = []
            while queue:
                curr = queue.pop(0)
                ordered.append(curr)
                for neighbor in sorted(adjacency[curr]):
                    in_degree[neighbor] -= 1
                    if in_degree[neighbor] == 0:
                        queue.append(neighbor)
                queue.sort()
            if len(ordered) != len(in_degree):
                return None
            return ordered
        except Exception as exc:  # a programming error, not a wiring mistake
            raise RuntimeError("ExecutionPlanCompiler.s_Sort failed") from exc
        finally:
            pass

    @staticmethod
    def c_CollectReachable(start_id: str, neighbours: dict[str, list[str]]) -> set[str]:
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
            raise RuntimeError("ExecutionPlanCompiler.c_CollectReachable failed") from exc
        finally:
            pass

    @staticmethod
    def s_FindActiveNodes(
        node_ids: Collection[str],
        edges: list[GraphEdge],
    ) -> tuple[frozenset[str], bool]:
        """Return (node ids on input -> output paths, whether such a path exists).

        Disconnected orphans are left out. Without both an input and an output node there is
        no path, so no node is active.
        """
        try:
            if (
                GraphConstants.INPUT_NODE_ID not in node_ids
                or GraphConstants.OUTPUT_NODE_ID not in node_ids
            ):
                return (frozenset(), False)
            successors: dict[str, list[str]] = {nid: [] for nid in node_ids}
            predecessors: dict[str, list[str]] = {nid: [] for nid in node_ids}
            for edge in edges:
                successors[edge.m_source_id].append(edge.m_target_id)
                predecessors[edge.m_target_id].append(edge.m_source_id)
            from_input = ExecutionPlanCompiler.c_CollectReachable(
                GraphConstants.INPUT_NODE_ID, successors
            )
            if GraphConstants.OUTPUT_NODE_ID not in from_input:
                return (frozenset(), False)
            to_output = ExecutionPlanCompiler.c_CollectReachable(
                GraphConstants.OUTPUT_NODE_ID, predecessors
            )
            return (frozenset(to_output), True)
        except Exception as exc:  # "no path" would compile cleanly and mute the output
            raise RuntimeError("ExecutionPlanCompiler.s_FindActiveNodes failed") from exc
        finally:
            pass

    @staticmethod
    def s_FindWireProblem(names: Mapping[str, str], edges: list[GraphEdge]) -> str:
        """Return the rule these wires break that no further wire can mend, or "".

        Too many wires, a node wired to itself, a wire into an input the node does not have,
        a second wire into an input, a loop. names has the display name of every node id, "" when
        there is none; every end must be one of the ids. The active
        nodes run one after another, so a second wire into an input would not mix two sounds
        but put both nodes in series on the voice.
        """
        try:
            if len(edges) > GraphConstants.MAX_EDGES:
                return GraphConstants.MSG_MAX_EDGES
            taken: set[tuple[str, InputPortRole]] = set()
            for edge in edges:
                if edge.m_source_id == edge.m_target_id:
                    return FilterMessage.s_Name(
                        GraphConstants.MSG_SELF_LOOP, names[edge.m_source_id]
                    )
                is_reference = edge.m_target_port == InputPortRole.ANC_REF
                if is_reference and edge.m_target_id not in GraphConstants.REFERENCE_INPUT_NODE_IDS:
                    return FilterMessage.s_Name(
                        GraphConstants.MSG_NO_REFERENCE_INPUT, names[edge.m_target_id]
                    )
                port = (edge.m_target_id, edge.m_target_port)
                if port in taken:
                    return FilterMessage.s_Name(GraphConstants.MSG_INPUT_TAKEN, names[port[0]])
                taken.add(port)
            if ExecutionPlanCompiler.s_Sort(names, edges) is None:
                return GraphConstants.MSG_CYCLE_DETECTED
            return ""
        except Exception as exc:
            raise RuntimeError("ExecutionPlanCompiler.s_FindWireProblem failed") from exc
        finally:
            pass

    @staticmethod
    def s_FindUnfedSource(node_ids: Collection[str], edges: list[GraphEdge]) -> str:
        """Return a node that feeds the voice chain but gets no sound itself, or "".

        It would run in series on the voice. A reference microphone may have no input: it
        feeds the ANC_REF input, not the voice.
        """
        try:
            active, _is_complete = ExecutionPlanCompiler.s_FindActiveNodes(node_ids, edges)
            fed = {edge.m_target_id for edge in edges} | {GraphConstants.INPUT_NODE_ID}
            for edge in edges:
                source_id = edge.m_source_id
                is_on_voice = edge.m_target_port == InputPortRole.MAIN and source_id in active
                if is_on_voice and source_id not in fed:
                    return source_id
            return ""
        except Exception as exc:
            raise RuntimeError("ExecutionPlanCompiler.s_FindUnfedSource failed") from exc
        finally:
            pass

    @staticmethod
    def s_FindWiringProblem(names: Mapping[str, str], edges: list[GraphEdge]) -> str:
        """Return why these wires cannot run as one chain, or "" when they can."""
        try:
            problem = ExecutionPlanCompiler.s_FindWireProblem(names, edges)
            if problem:
                return problem
            unfed = ExecutionPlanCompiler.s_FindUnfedSource(names, edges)
            if not unfed:
                return ""
            return FilterMessage.s_Name(GraphConstants.MSG_NODE_WITHOUT_INPUT, names[unfed])
        except Exception as exc:
            raise RuntimeError("ExecutionPlanCompiler.s_FindWiringProblem failed") from exc
        finally:
            pass

    @staticmethod
    def s_LeadsToOutput(edges: list[GraphEdge]) -> bool:
        """Return True when the wires lead from the input node to the output node."""
        try:
            node_ids = {GraphConstants.INPUT_NODE_ID, GraphConstants.OUTPUT_NODE_ID}
            node_ids.update(edge.m_source_id for edge in edges)
            node_ids.update(edge.m_target_id for edge in edges)
            _active, has_path = ExecutionPlanCompiler.s_FindActiveNodes(node_ids, edges)
            return has_path
        except Exception as exc:
            raise RuntimeError("ExecutionPlanCompiler.s_LeadsToOutput failed") from exc
        finally:
            pass
