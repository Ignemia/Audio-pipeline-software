"""Plan helpers scoped to GraphBlockExecutor."""

from src.dsp_core import OutputPortRole
from src.dsp_graph.compiled_execution_plan import CompiledExecutionPlan


def Executor_Used_Ports(plan: CompiledExecutionPlan, node_id: str) -> frozenset[OutputPortRole]:
    """Return the optional output ports of a node that have an active cable."""
    try:
        return frozenset(
            edge.m_get_source_port()
            for target_id in plan.m_get_ordered_ids()
            for edge in plan.m_get_inputs_for_node(target_id)
            if edge.m_get_source_id() == node_id
            and edge.m_get_source_port() != OutputPortRole.MAIN
        )
    except Exception:
        return frozenset()
    finally:
        pass
