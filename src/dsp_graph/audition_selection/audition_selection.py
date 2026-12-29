"""What the user picked to listen to: the audition mode and its nodes."""

from dataclasses import dataclass

from src.dsp_graph.audition_constants import AuditionConstants
from src.dsp_graph.enums import AuditionMode
from src.dsp_graph.graph_constants import GraphConstants


@dataclass(frozen=True)
class AuditionSelection:
    """Immutable descriptor of the user's currently selected audition target(s)."""

    m_mode: AuditionMode = AuditionMode.MASTER_OUTPUT
    m_selected_ids: tuple[str, ...] = (GraphConstants.OUTPUT_NODE_ID,)

    @staticmethod
    def s_FromNodeIds(
        node_ids: list[str] | tuple[str, ...],
        explicit_mode: AuditionMode | None = None,
    ) -> "AuditionSelection":
        """Construct canonical AuditionSelection from node IDs."""
        try:
            cleaned = tuple(
                dict.fromkeys(nid.strip() for nid in node_ids if nid and nid.strip())
            )
            if explicit_mode == AuditionMode.MULTI_SUBCHAIN:
                return AuditionSelection(
                    m_mode=AuditionMode.MULTI_SUBCHAIN, m_selected_ids=cleaned
                )
            if not cleaned or cleaned == (GraphConstants.OUTPUT_NODE_ID,):
                return AuditionSelection(
                    m_mode=AuditionMode.MASTER_OUTPUT,
                    m_selected_ids=(GraphConstants.OUTPUT_NODE_ID,),
                )
            if cleaned == (GraphConstants.INPUT_NODE_ID,):
                return AuditionSelection(
                    m_mode=AuditionMode.MIC_INPUT,
                    m_selected_ids=(GraphConstants.INPUT_NODE_ID,),
                )
            if len(cleaned) == 1:
                return AuditionSelection(m_mode=AuditionMode.SOLO_NODE, m_selected_ids=cleaned)
            return AuditionSelection(m_mode=AuditionMode.MULTI_SUBCHAIN, m_selected_ids=cleaned)
        except Exception:
            return AuditionSelection()
        finally:
            pass

    def m_get_display_label(self) -> str:
        """Return human-readable monitoring label for the status bar and manifests."""
        try:
            if self.m_mode == AuditionMode.MASTER_OUTPUT:
                return AuditionConstants.LABEL_MASTER
            if self.m_mode == AuditionMode.MIC_INPUT:
                return AuditionConstants.LABEL_INPUT_NODE
            if self.m_mode == AuditionMode.SOLO_NODE:
                return AuditionConstants.LABEL_SOLO.format(
                    input_id=GraphConstants.INPUT_NODE_ID, node_id=self.m_selected_ids[0]
                )
            if not self.m_selected_ids:
                return AuditionConstants.LABEL_RAW_BYPASS
            joined = AuditionConstants.CHAIN_SEPARATOR.join(self.m_selected_ids)
            return AuditionConstants.LABEL_CHAIN.format(node_ids=joined)
        except Exception:
            return AuditionConstants.LABEL_MASTER
        finally:
            pass

    def m_to_dict(self) -> dict[str, object]:
        """Serialize selection for REST API responses."""
        try:
            return {
                AuditionConstants.KEY_MODE: self.m_mode.value,
                AuditionConstants.KEY_SELECTED_IDS: list(self.m_selected_ids),
                AuditionConstants.KEY_LABEL: self.m_get_display_label(),
            }
        except Exception:
            return {}
        finally:
            pass
