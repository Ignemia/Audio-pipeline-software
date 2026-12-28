"""Deterministic gain scaling test node."""

import copy

import numpy as np

from src.dsp_core import AudioNode


class ScalingProbeNode(AudioNode):
    """Deterministic gain scaling node for testing exact audition sub-chain composition."""

    def __init__(self, node_id: str, factor: float) -> None:
        """Initialize scaling probe node with deterministic scalar factor."""
        try:
            super().__init__(node_id=node_id, name=f"Scale {factor}x")
            self.__m_factor: float = factor
        except Exception:
            raise
        finally:
            pass

    def m_create_audition_clone(self) -> AudioNode:
        """Copy the whole node: the constructor does not take what the default clone passes."""
        try:
            clone = copy.deepcopy(self)
            clone.m_reset()
            return clone
        except Exception:
            raise
        finally:
            pass

    def m_process_core(self, audio_buffer: np.ndarray) -> np.ndarray:
        """Scale input buffer by configured scalar factor."""
        try:
            return (audio_buffer * self.__m_factor).astype(np.float32)
        except Exception:
            raise
        finally:
            pass
