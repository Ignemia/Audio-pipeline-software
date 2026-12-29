"""Helper of AuditionController: the order of a selection."""

from src.dsp_graph import AudioGraphService


def Api_Order_Audition_Ids(
    graph: AudioGraphService,
    normalized_ids: list[str],
) -> list[str]:
    """Order multi-node audition selections according to active execution plan order."""
    try:
        if len(normalized_ids) <= 1:
            return normalized_ids
        plan = graph.m_get_active_plan()
        ordered_subset = [nid for nid in plan.m_get_ordered_ids() if nid in normalized_ids]
        remaining = [nid for nid in normalized_ids if nid not in ordered_subset]
        return ordered_subset + remaining
    except Exception:
        return normalized_ids
    finally:
        pass
