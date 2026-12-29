"""Helper of AuditionController: the order of a selection."""

from src.dsp_graph import INodeGraphView


def Api_Order_Audition_Ids(
    graph: INodeGraphView,
    normalized_ids: list[str],
) -> list[str]:
    """Order multi-node audition selections according to active execution plan order."""
    try:
        if len(normalized_ids) <= 1:
            return normalized_ids
        plan = graph.m_get_active_plan()
        ordered_subset = [node_id for node_id in plan.m_ordered_ids if node_id in normalized_ids]
        remaining = [node_id for node_id in normalized_ids if node_id not in ordered_subset]
        return ordered_subset + remaining
    except Exception:
        return normalized_ids
    finally:
        pass
