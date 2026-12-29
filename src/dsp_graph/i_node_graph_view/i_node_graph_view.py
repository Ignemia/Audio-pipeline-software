"""Read-only access to the nodes and the plan of the audio graph."""

from abc import ABC, abstractmethod

from src.dsp_core import AudioNode, ServiceResult
from src.dsp_graph.compiled_execution_plan import CompiledExecutionPlan
from src.dsp_graph.graph_edge import GraphEdge


class INodeGraphView(ABC):
    """What a user of the graph needs who looks nodes up but never registers or rewires them."""

    @abstractmethod
    def m_get_node(self, node_id: str) -> ServiceResult[AudioNode]:
        """Look up a registered node by its id."""
        ...

    @abstractmethod
    def m_get_all_nodes(self) -> list[AudioNode]:
        """Return all registered nodes."""
        ...

    @abstractmethod
    def m_get_edges(self) -> list[GraphEdge]:
        """Return the wires between the nodes."""
        ...

    @abstractmethod
    def m_has_cycle(self, candidate_edges: list[GraphEdge]) -> bool:
        """Return True if candidate_edges would introduce any directed cycle."""
        ...

    @abstractmethod
    def m_find_wiring_problem(self, candidate_edges: list[GraphEdge]) -> str:
        """Return why these wires between known nodes would be refused, or ""."""
        ...

    @abstractmethod
    def m_get_plan_with_edges(self) -> tuple[CompiledExecutionPlan, list[GraphEdge]]:
        """Return the active plan and the wires it was compiled from, as one snapshot."""
        ...

    @abstractmethod
    def m_get_active_plan(self) -> CompiledExecutionPlan:
        """Return the plan that the DSP thread runs."""
        ...
