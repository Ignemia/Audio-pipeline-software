"""What the user picked to listen to: the audition mode and its nodes."""

from src.dsp_graph.audition_constants import AuditionConstants
from src.dsp_graph.enums import AuditionMode
from src.dsp_graph.graph_constants import GraphConstants


class AuditionSelection:
    """Immutable descriptor of the user's currently selected audition target(s)."""

    def __init__(
        self,
        mode: AuditionMode = AuditionMode.MASTER_OUTPUT,
        selected_node_ids: tuple[str, ...] = (GraphConstants.OUTPUT_NODE_ID,),
    ) -> None:
        """Initialize audition mode and target node ID tuple."""
        try:
            self.__m_mode: AuditionMode = mode
            self.__m_selected_ids: tuple[str, ...] = selected_node_ids
        except Exception as exc:
            raise ValueError("Failed to initialize AuditionSelection") from exc
        finally:
            pass

    @staticmethod
    def s_TryParseMode(raw: object) -> AuditionMode | None:
        """Parse an optional explicit audition mode string into AuditionMode."""
        try:
            if not isinstance(raw, str):
                return None
            cleaned = raw.strip().lower()
            for member in AuditionMode:
                if member.value == cleaned:
                    return member
            return None
        except Exception:
            return None
        finally:
            pass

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
                    mode=AuditionMode.MULTI_SUBCHAIN, selected_node_ids=cleaned
                )
            if not cleaned or cleaned == (GraphConstants.OUTPUT_NODE_ID,):
                return AuditionSelection(
                    mode=AuditionMode.MASTER_OUTPUT,
                    selected_node_ids=(GraphConstants.OUTPUT_NODE_ID,),
                )
            if cleaned == (GraphConstants.INPUT_NODE_ID,):
                return AuditionSelection(
                    mode=AuditionMode.RAW_INPUT,
                    selected_node_ids=(GraphConstants.INPUT_NODE_ID,),
                )
            if len(cleaned) == 1:
                return AuditionSelection(mode=AuditionMode.SOLO_NODE, selected_node_ids=cleaned)
            return AuditionSelection(mode=AuditionMode.MULTI_SUBCHAIN, selected_node_ids=cleaned)
        except Exception:
            return AuditionSelection()
        finally:
            pass

    def m_get_mode(self) -> AuditionMode:
        """Return active audition mode enum."""
        try:
            return self.__m_mode
        except Exception:
            return AuditionMode.MASTER_OUTPUT
        finally:
            pass

    def m_get_selected_ids(self) -> tuple[str, ...]:
        """Return tuple of selected node IDs."""
        try:
            return self.__m_selected_ids
        except Exception:
            return (GraphConstants.OUTPUT_NODE_ID,)
        finally:
            pass

    def m_get_display_label(self) -> str:
        """Return human-readable monitoring label for the status bar and manifests."""
        try:
            if self.__m_mode == AuditionMode.MASTER_OUTPUT:
                return AuditionConstants.LABEL_MASTER
            if self.__m_mode == AuditionMode.RAW_INPUT:
                return AuditionConstants.LABEL_INPUT_NODE
            if self.__m_mode == AuditionMode.SOLO_NODE:
                return f"Solo ({GraphConstants.INPUT_NODE_ID} -> {self.__m_selected_ids[0]})"
            if not self.__m_selected_ids:
                return AuditionConstants.LABEL_RAW_BYPASS
            joined = " -> ".join(self.__m_selected_ids)
            return f"Chain ({joined})"
        except Exception:
            return AuditionConstants.LABEL_MASTER
        finally:
            pass

    def m_to_dict(self) -> dict[str, object]:
        """Serialize selection for REST API responses."""
        try:
            return {
                AuditionConstants.KEY_MODE: self.__m_mode.value,
                AuditionConstants.KEY_SELECTED_IDS: list(self.__m_selected_ids),
                AuditionConstants.KEY_LABEL: self.m_get_display_label(),
            }
        except Exception:
            return {}
        finally:
            pass

    def __eq__(self, other: object) -> bool:
        """Return True if other represents identical audition selection."""
        try:
            if not isinstance(other, AuditionSelection):
                return False
            return (
                self.__m_mode == other.__m_mode
                and self.__m_selected_ids == other.__m_selected_ids
            )
        except Exception:
            return False
        finally:
            pass

