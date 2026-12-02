"""Shadow slot."""



from src.dsp_core import (
    AudioNode,
)


class ShadowSlot:
    """Tracks one isolated audition shadow AudioNode and its synced parameter version."""

    def __init__(self, node: AudioNode, synced_version: int) -> None:
        self._node: AudioNode = node
        self._synced_version: int = synced_version

    def get_node(self) -> AudioNode:
        """Return isolated shadow AudioNode instance."""
        return self._node

    def get_synced_version(self) -> int:
        """Return last synchronized primary parameter version."""
        return self._synced_version

    def set_synced_version(self, version: int) -> bool:
        """Record synchronized parameter version."""
        self._synced_version = version
        return True
