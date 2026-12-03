"""Audition selection."""

from src.dsp_graph.audition_constants import AuditionConstants
from src.dsp_graph.audition_mode import AuditionMode
from src.dsp_graph.graph_constants import GraphConstants


class AuditionSelection:
    """Immutable descriptor of the user's currently selected audition target(s)."""

    def __init__(
        self,
        mode: AuditionMode = AuditionMode.MASTER_OUTPUT,
        selected_node_ids: tuple[str, ...] = (GraphConstants.OUTPUT_NODE_ID,),
    ) -> None:
        self._mode: AuditionMode = mode
        self._selected_ids: tuple[str, ...] = selected_node_ids

    @classmethod
    def try_parse_mode(cls, raw: object) -> AuditionMode | None:
        """Parse an optional explicit audition mode string into AuditionMode."""
        if not isinstance(raw, str):
            return None
        cleaned = raw.strip().lower()
        for member in AuditionMode:
            if member.value == cleaned:
                return member
        return None

    @classmethod
    def from_node_ids(
        cls,
        node_ids: list[str] | tuple[str, ...],
        explicit_mode: AuditionMode | None = None,
    ) -> "AuditionSelection":
        """Construct canonical AuditionSelection from single-popup, Shift-clicked, or strict multi
        node
        IDs.
        """
        cleaned = tuple(dict.fromkeys(nid.strip() for nid in node_ids if nid and nid.strip()))
        if explicit_mode == AuditionMode.MULTI_SUBCHAIN:
            return cls(mode=AuditionMode.MULTI_SUBCHAIN, selected_node_ids=cleaned)
        if not cleaned or cleaned == (GraphConstants.OUTPUT_NODE_ID,):
            return cls(
                mode=AuditionMode.MASTER_OUTPUT,
                selected_node_ids=(GraphConstants.OUTPUT_NODE_ID,),
            )
        if cleaned == (GraphConstants.INPUT_NODE_ID,):
            return cls(
                mode=AuditionMode.RAW_INPUT,
                selected_node_ids=(GraphConstants.INPUT_NODE_ID,),
            )
        if len(cleaned) == 1:
            return cls(mode=AuditionMode.SOLO_NODE, selected_node_ids=cleaned)
        return cls(mode=AuditionMode.MULTI_SUBCHAIN, selected_node_ids=cleaned)

    def get_mode(self) -> AuditionMode:
        """Return active audition mode enum."""
        return self._mode

    def get_selected_ids(self) -> tuple[str, ...]:
        """Return tuple of selected node IDs."""
        return self._selected_ids

    def get_display_label(self) -> str:
        """Return human-readable monitoring label for top bar and recording manifests."""
        if self._mode == AuditionMode.MASTER_OUTPUT:
            return AuditionConstants.LABEL_MASTER
        if self._mode == AuditionMode.RAW_INPUT:
            return AuditionConstants.LABEL_INPUT_NODE
        if self._mode == AuditionMode.SOLO_NODE:
            return f"Solo ({GraphConstants.INPUT_NODE_ID} -> {self._selected_ids[0]})"
        if not self._selected_ids:
            return AuditionConstants.LABEL_RAW_BYPASS
        joined = " -> ".join(self._selected_ids)
        return f"Chain ({joined})"

    def to_dict(self) -> dict[str, object]:
        """Serialize selection for REST API responses."""
        return {
            AuditionConstants.KEY_MODE: self._mode.value,
            AuditionConstants.KEY_SELECTED_IDS: list(self._selected_ids),
            AuditionConstants.KEY_LABEL: self.get_display_label(),
        }

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, AuditionSelection):
            return False
        return self._mode == other._mode and self._selected_ids == other._selected_ids
