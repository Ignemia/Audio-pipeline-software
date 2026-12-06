"""Test helper node capturing received reference buffers on Master and Shadow clones."""

import numpy as np

from src.dsp_core import (
    AudioNode,
    IReferenceAwareNode,
    NodeImplementationStatus,
)


class ReferenceEchoProbeNode(AudioNode, IReferenceAwareNode):
    """Test helper capturing received reference buffers on Master and Shadow clones."""

    def __init__(self, node_id: str = "aec") -> None:
        """Initialize reference echo probe node."""
        try:
            super().__init__(
                node_id=node_id,
                name="Echo Probe",
                implementation_status=NodeImplementationStatus.IMPLEMENTED,
            )
            self.m_seen_refs: list[np.ndarray] = []
            self.m_seen_sig: list[bool] = []
            self.__m_ref: np.ndarray = np.zeros(0, dtype=np.float32)
            self.__m_has_sig: bool = False
        except Exception:
            raise
        finally:
            pass

    def m_set_reference_buffer(self, ref_buffer: np.ndarray, has_signal: bool) -> bool:
        """Capture latest speaker reference buffer copy and signal state."""
        try:
            self.__m_ref = ref_buffer.copy()
            self.__m_has_sig = has_signal
            self.m_seen_refs.append(self.__m_ref)
            self.m_seen_sig.append(has_signal)
            return True
        except Exception:
            raise
        finally:
            pass

    def m_has_reference_signal(self) -> bool:
        """Return captured reference-active state."""
        try:
            return self.__m_has_sig
        except Exception:
            raise
        finally:
            pass

    def m_create_audition_clone(self) -> AudioNode:
        """Return synchronized audition shadow clone."""
        try:
            clone = ReferenceEchoProbeNode(node_id=self.m_node_id)
            clone.m_sync_from(self)
            return clone
        except Exception:
            raise
        finally:
            pass

    def m_process_core(self, audio_buffer: np.ndarray) -> np.ndarray:
        """Subtract captured reference signal from microphone block."""
        try:
            if self.__m_ref.shape[0] == audio_buffer.shape[0]:
                return (audio_buffer - self.__m_ref).astype(np.float32)
            return audio_buffer
        except Exception:
            raise
        finally:
            pass
