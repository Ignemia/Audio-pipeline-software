"""Turns the nodes and wires of the audio graph into a frozen execution order."""

from src.dsp_core import AudioNode, ServiceResult, StatusCode
from src.dsp_graph.compiled_execution_plan import CompiledExecutionPlan
from src.dsp_graph.enums import InputPortRole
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
            inputs_by_node: dict[str, list[GraphEdge]] = {}
            for edge in edges:
                if edge.m_get_source_id() in reachable and edge.m_get_target_id() in reachable:
                    inputs_by_node.setdefault(edge.m_get_target_id(), []).append(edge)
            plan = CompiledExecutionPlan(
                version=version,
                ordered_nodes=tuple(nodes[nid] for nid in active_ids),
                ordered_ids=active_ids,
                inputs_by_node={nid: tuple(inputs) for nid, inputs in inputs_by_node.items()},
                reachable_ids=reachable,
                has_complete_path=has_complete,
                nodes_by_id=dict(nodes),
            )
            return ServiceResult.s_Ok(plan, GraphConstants.MSG_PLAN_COMPILED)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), code=StatusCode.ERROR)
        finally:
            pass

    @staticmethod
    def s_Sort(
        nodes: dict[str, AudioNode],
        edges: list[GraphEdge],
    ) -> list[str] | None:
        """Execute deterministic Kahn's topological sort O(V + E).

        Returns None for edges that are no DAG over the nodes: a cycle, a self-loop or an
        unknown end.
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
            if len(ordered) != len(nodes):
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
        nodes: dict[str, AudioNode],
        edges: list[GraphEdge],
    ) -> tuple[frozenset[str], bool]:
        """Return (node ids on input -> output paths, whether such a path exists).

        Disconnected orphans are left out. Without both an input and an output node there is
        no path, so no node is active.
        """
        try:
            if (
                GraphConstants.INPUT_NODE_ID not in nodes
                or GraphConstants.OUTPUT_NODE_ID not in nodes
            ):
                return (frozenset(), False)
            successors: dict[str, list[str]] = {nid: [] for nid in nodes}
            predecessors: dict[str, list[str]] = {nid: [] for nid in nodes}
            for edge in edges:
                successors[edge.m_get_source_id()].append(edge.m_get_target_id())
                predecessors[edge.m_get_target_id()].append(edge.m_get_source_id())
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
    def s_FindWiringProblem(nodes: dict[str, AudioNode], edges: list[GraphEdge]) -> str:
        """Return why these wires cannot run as one chain, or "" when they can.

        The active nodes run one after another, so a second wire into an input would not mix two
        sounds but put both nodes in series on the voice; a node without an input would join the
        same way. A reference microphone may do that: it feeds the ANC_REF input, not the voice.
        """
        try:
            taken: set[tuple[str, InputPortRole]] = set()
            for edge in edges:
                port = (edge.m_get_target_id(), edge.m_get_target_port())
                if port in taken:
                    return f"{GraphConstants.MSG_INPUT_TAKEN} '{port[0]}'"
                taken.add(port)
            active, _is_complete = ExecutionPlanCompiler.s_FindActiveNodes(nodes, edges)
            fed = {edge.m_get_target_id() for edge in edges} | {GraphConstants.INPUT_NODE_ID}
            for edge in edges:
                source_id = edge.m_get_source_id()
                is_on_voice = edge.m_get_target_port() == InputPortRole.MAIN and source_id in active
                if is_on_voice and source_id not in fed:
                    return f"{GraphConstants.MSG_NODE_WITHOUT_INPUT}: '{source_id}'"
            return ""
        except Exception as exc:
            raise RuntimeError("ExecutionPlanCompiler.s_FindWiringProblem failed") from exc
        finally:
            pass
