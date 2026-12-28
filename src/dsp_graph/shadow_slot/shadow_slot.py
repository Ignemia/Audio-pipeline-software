"""One audition copy of a node and the parameter version it was synced to."""

from src.dsp_core import AudioNode


class ShadowSlot:
    """Tracks one isolated audition shadow AudioNode and its synced parameter version."""

    def __init__(self, node: AudioNode, synced_version: int) -> None:
        """Initialize shadow slot with cloned node and parameter version."""
        try:
            self.__m_node: AudioNode = node
            self.__m_synced_version: int = synced_version
            self.__m_failed_version: int | None = None
            self.__m_last_block: int = 0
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

    def m_get_failed_version(self) -> int | None:
        """Return the primary version whose copy was refused last, or None."""
        try:
            return self.__m_failed_version
        except Exception:
            return None
        finally:
            pass

    def m_set_failed_version(self, version: int) -> bool:
        """Record a refused copy, so that the audio thread does not repeat it every block."""
        try:
            self.__m_failed_version = version
            return True
        except Exception:
            return False
        finally:
            pass

    def m_get_last_block(self) -> int:
        """Return the pipeline block in which this clone was last rendered."""
        try:
            return self.__m_last_block
        except Exception:
            return 0
        finally:
            pass

    def m_set_last_block(self, block: int) -> bool:
        """Record the pipeline block in which this clone was rendered."""
        try:
            self.__m_last_block = block
            return True
        except Exception:
            return False
        finally:
            pass
