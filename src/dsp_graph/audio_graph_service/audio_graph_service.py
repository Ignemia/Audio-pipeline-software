"""Node topology of the audio graph and its compilation into an execution order."""

import threading

from src.dsp_core import AudioNode, ServiceResult, StatusCode
from src.dsp_graph.audio_graph_service.utils import (
    Graph_Find_Active_Nodes,
    Graph_Find_Wiring_Problem,
    Graph_Kahn_Sort,
)
from src.dsp_graph.compiled_execution_plan import CompiledExecutionPlan
from src.dsp_graph.enums import InputPortRole
from src.dsp_graph.graph_constants import GraphConstants
from src.dsp_graph.graph_edge import GraphEdge
from src.dsp_graph.graph_json_keys import GraphJsonKeys
from src.dsp_graph.i_node_graph_view import INodeGraphView


class AudioGraphService(INodeGraphView):
    """Manages audio node topology, cycle rejection, and Kahn's compilation."""

    def __init__(self) -> None:
        """Initialize empty audio graph topology and compiled plan."""
        try:
            self.__m_lock: threading.RLock = threading.RLock()
            self.__m_nodes: dict[str, AudioNode] = {}
            self.__m_edges: list[GraphEdge] = []
            self.__m_revision: int = 0
            self.__m_compiled_plan: CompiledExecutionPlan = CompiledExecutionPlan(
                version=0,
                ordered_nodes=(),
                ordered_ids=(),
                inputs_by_node={},
                reachable_ids=frozenset(),
                has_complete_path=False,
                nodes_by_id={},
            )
        except Exception as exc:
            raise RuntimeError("Failed to initialize AudioGraphService") from exc
        finally:
            pass

    def m_register_node(self, node: AudioNode) -> ServiceResult[bool]:
        """Register a unique AudioNode instance in the graph."""
        try:
            with self.__m_lock:
                node_id = node.m_get_node_id()
                if node_id in self.__m_nodes:
                    return ServiceResult.s_Err(
                        f"{GraphConstants.MSG_NODE_EXISTS}: '{node_id}'",
                        code=StatusCode.INVALID_PARAMETER,
                        data=False,
                    )
                if len(self.__m_nodes) >= GraphConstants.MAX_NODES:
                    return ServiceResult.s_Err(
                        GraphConstants.MSG_MAX_NODES,
                        code=StatusCode.INVALID_PARAMETER,
                        data=False,
                    )
                self.__m_nodes[node_id] = node
                compiled = self.__m_compile_locked(self.__m_edges)
                if compiled.m_is_err():
                    del self.__m_nodes[node_id]
                    return ServiceResult.s_Err(
                        compiled.m_get_message(), code=compiled.m_get_code(), data=False
                    )
                return ServiceResult.s_Ok(True, GraphConstants.MSG_NODE_REGISTERED)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), code=StatusCode.ERROR, data=False)
        finally:
            pass

    def m_remove_node(self, node_id: str) -> ServiceResult[bool]:
        """Remove a node and attached edges, recompiling the active plan."""
        try:
            with self.__m_lock:
                if node_id not in self.__m_nodes:
                    return ServiceResult.s_Err(
                        f"{GraphConstants.MSG_NODE_NOT_FOUND}: '{node_id}'",
                        code=StatusCode.NOT_FOUND,
                        data=False,
                    )
                previous_nodes, previous_edges = dict(self.__m_nodes), self.__m_edges
                del self.__m_nodes[node_id]
                self.__m_edges = [
                    e
                    for e in self.__m_edges
                    if e.m_get_source_id() != node_id and e.m_get_target_id() != node_id
                ]
                compiled = self.__m_compile_locked(self.__m_edges)
                if compiled.m_is_err():  # the plan still runs the node: keep the tables alike
                    self.__m_nodes, self.__m_edges = previous_nodes, previous_edges
                    return ServiceResult.s_Err(
                        compiled.m_get_message(), code=compiled.m_get_code(), data=False
                    )
                return ServiceResult.s_Ok(True, GraphConstants.MSG_NODE_REMOVED)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), code=StatusCode.ERROR, data=False)
        finally:
            pass

    def m_get_node(self, node_id: str) -> ServiceResult[AudioNode]:
        """Look up a registered AudioNode by ID."""
        try:
            with self.__m_lock:
                node = self.__m_nodes.get(node_id)
                if node is None:
                    return ServiceResult.s_Err(
                        f"{GraphConstants.MSG_NODE_NOT_FOUND}: '{node_id}'",
                        code=StatusCode.NOT_FOUND,
                    )
                return ServiceResult.s_Ok(node)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), code=StatusCode.ERROR)
        finally:
            pass

    def m_get_all_nodes(self) -> list[AudioNode]:
        """Return shallow list of all registered AudioNode instances."""
        try:
            with self.__m_lock:
                return list(self.__m_nodes.values())
        except Exception:
            return []
        finally:
            pass

    def m_get_edges(self) -> list[GraphEdge]:
        """Return shallow copy of active directed edges."""
        try:
            with self.__m_lock:
                return list(self.__m_edges)
        except Exception:
            return []
        finally:
            pass

    def m_get_active_plan(self) -> CompiledExecutionPlan:
        """Lock-free atomic read of the current frozen execution plan."""
        try:
            return self.__m_compiled_plan
        except Exception as exc:
            raise RuntimeError("Compiled plan unavailable") from exc
        finally:
            pass

    def m_add_edge(self, edge: GraphEdge) -> ServiceResult[CompiledExecutionPlan]:
        """Add one edge transactionally; rolls back if it introduces a cycle."""
        try:
            with self.__m_lock:
                candidate = list(self.__m_edges)
                if edge not in candidate:
                    candidate.append(edge)
                return self.m_replace_edges(candidate)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), code=StatusCode.ERROR)
        finally:
            pass

    def m_remove_edge(
        self,
        source_id: str,
        target_id: str,
        target_port: InputPortRole = InputPortRole.MAIN,
    ) -> ServiceResult[CompiledExecutionPlan]:
        """Remove matching edge and recompile topology."""
        try:
            with self.__m_lock:
                target_edge = GraphEdge(
                    source_id=source_id, target_id=target_id, target_port=target_port
                )
                candidate = [e for e in self.__m_edges if e != target_edge]
                return self.m_replace_edges(candidate)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), code=StatusCode.ERROR)
        finally:
            pass

    def m_replace_edges(
        self, candidate_edges: list[GraphEdge]
    ) -> ServiceResult[CompiledExecutionPlan]:
        """Refuse unknown ends, cycles and wires that cannot run as one chain; swap the plan."""
        try:
            with self.__m_lock:
                if len(candidate_edges) > GraphConstants.MAX_EDGES:
                    return ServiceResult.s_Err(
                        GraphConstants.MSG_MAX_EDGES, code=StatusCode.INVALID_PARAMETER
                    )
                unique_edges: list[GraphEdge] = list(dict.fromkeys(candidate_edges))
                for edge in unique_edges:
                    src = edge.m_get_source_id()
                    dst = edge.m_get_target_id()
                    if src not in self.__m_nodes or dst not in self.__m_nodes:
                        return ServiceResult.s_Err(
                            f"{GraphConstants.MSG_NODE_NOT_FOUND}: '{src}' -> '{dst}'",
                            code=StatusCode.NOT_FOUND,
                        )
                    if src == dst:
                        return ServiceResult.s_Err(
                            f"{GraphConstants.MSG_SELF_LOOP}: '{src}'",
                            code=StatusCode.INVALID_PARAMETER,
                        )
                problem = Graph_Find_Wiring_Problem(self.__m_nodes, unique_edges)
                if problem:
                    return ServiceResult.s_Err(problem, code=StatusCode.INVALID_PARAMETER)
                compile_res = self.__m_compile_locked(unique_edges)
                if compile_res.m_is_err():
                    return compile_res
                self.__m_edges = unique_edges
                return compile_res
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), code=StatusCode.ERROR)
        finally:
            pass

    def m_has_cycle(self, candidate_edges: list[GraphEdge]) -> bool:
        """Return True if candidate_edges would introduce any directed cycle."""
        try:
            with self.__m_lock:
                return Graph_Kahn_Sort(self.__m_nodes, candidate_edges) is None
        except Exception as exc:
            raise RuntimeError("Failed to check the edges for a cycle") from exc
        finally:
            pass

    def m_find_wiring_problem(self, candidate_edges: list[GraphEdge]) -> str:
        """Return why m_replace_edges would refuse wires between known nodes, or ""."""
        try:
            with self.__m_lock:
                return Graph_Find_Wiring_Problem(
                    self.__m_nodes, list(dict.fromkeys(candidate_edges))
                )
        except Exception as exc:
            raise RuntimeError("Failed to check the wires") from exc
        finally:
            pass

    def m_compile_plan(self) -> ServiceResult[CompiledExecutionPlan]:
        """Recompile active edges into a fresh CompiledExecutionPlan snapshot."""
        try:
            with self.__m_lock:
                return self.__m_compile_locked(self.__m_edges)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), code=StatusCode.ERROR)
        finally:
            pass

    def __m_compile_locked(
        self, edges: list[GraphEdge]
    ) -> ServiceResult[CompiledExecutionPlan]:
        """Run Kahn's sort + active path pruning and publish new plan snapshot."""
        try:
            ordered_all = Graph_Kahn_Sort(self.__m_nodes, edges)
            if ordered_all is None:
                return ServiceResult.s_Err(
                    GraphConstants.MSG_CYCLE_DETECTED, code=StatusCode.INVALID_PARAMETER
                )
            reachable, has_complete = Graph_Find_Active_Nodes(self.__m_nodes, edges)
            active_ids = tuple(nid for nid in ordered_all if nid in reachable)
            active_nodes = tuple(self.__m_nodes[nid] for nid in active_ids)
            inputs_by_node: dict[str, list[GraphEdge]] = {}
            for edge in edges:
                if (
                    edge.m_get_source_id() in reachable
                    and edge.m_get_target_id() in reachable
                ):
                    inputs_by_node.setdefault(edge.m_get_target_id(), []).append(edge)
            frozen_inputs = {k: tuple(v) for k, v in inputs_by_node.items()}
            self.__m_revision += 1
            plan = CompiledExecutionPlan(
                version=self.__m_revision,
                ordered_nodes=active_nodes,
                ordered_ids=active_ids,
                inputs_by_node=frozen_inputs,
                reachable_ids=reachable,
                has_complete_path=has_complete,
                nodes_by_id=dict(self.__m_nodes),
            )
            self.__m_compiled_plan = plan
            return ServiceResult.s_Ok(plan, GraphConstants.MSG_PLAN_COMPILED)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), code=StatusCode.ERROR)
        finally:
            pass

    def m_to_topology_dict(self) -> dict[str, object]:
        """Serialize full graph nodes, edges, and compiled order for REST."""
        try:
            with self.__m_lock:
                return {
                    GraphJsonKeys.VERSION: self.__m_compiled_plan.m_get_version(),
                    GraphJsonKeys.NODES: [
                        {
                            "node_id": n.m_get_node_id(),
                            "name": n.m_get_name(),
                            "enabled": n.m_is_enabled(),
                            "mode": n.m_get_config_mode().value,
                            GraphJsonKeys.IMPLEMENTATION_STATUS: (
                                n.m_get_implementation_status().value
                            ),
                            GraphJsonKeys.IS_IMPLEMENTED: n.m_is_implemented(),
                            "params": n.m_get_all_parameters(),
                        }
                        for n in self.__m_nodes.values()
                    ],
                    GraphJsonKeys.EDGES: [e.m_to_dict() for e in self.__m_edges],
                    GraphJsonKeys.ORDERED_IDS: list(self.__m_compiled_plan.m_get_ordered_ids()),
                }
        except Exception:
            return {}
        finally:
            pass

