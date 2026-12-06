"""Shadow slot."""

from src.dsp_core import AudioNode


class ShadowSlot:
    """Tracks one isolated audition shadow AudioNode and its synced parameter version."""

    def __init__(self, node: AudioNode, synced_version: int) -> None:
        """Initialize shadow slot with cloned node and parameter version."""
        try:
            self.__m_node: AudioNode = node
            self.__m_synced_version: int = synced_version
        except Exception as exc:
            raise ValueError("Failed to initialize ShadowSlot") from exc
        finally:
            pass

    def m_get_node(self) -> AudioNode:
        """Return isolated shadow AudioNode instance."""
        try:
            return self.__m_node
        except Exception as exc:
            raise RuntimeError("ShadowSlot node unavailable") from exc
        finally:
            pass

    def m_get_synced_version(self) -> int:
        """Return last synchronized primary parameter version."""
        try:
            return self.__m_synced_version
        except Exception:
            return -1
        finally:
            pass

    def m_set_synced_version(self, version: int) -> bool:
        """Record synchronized parameter version."""
        try:
            self.__m_synced_version = version
            return True
        except Exception:
            return False
        finally:
            pass

