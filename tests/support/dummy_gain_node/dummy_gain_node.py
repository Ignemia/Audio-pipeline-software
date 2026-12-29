"""Concrete test AudioNode that applies a scalar gain multiplier."""

import copy

import numpy as np

from src.dsp_core import AudioNode


class DummyGainNode(AudioNode):
    """Concrete test AudioNode that applies a scalar gain multiplier."""

    PARAM_GAIN: str = "gain"

    def __init__(
        self,
        node_id: str = "dummy_gain",
        name: str = "Dummy Gain Node",
        default_gain: float = 2.0,
    ) -> None:
        """Initialize dummy gain node with configurable default gain."""
        try:
            super().__init__(node_id=node_id, name=name)
            self.m_set_parameter(self.PARAM_GAIN, default_gain)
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
        """Scale audio_buffer by configured gain parameter."""
        try:
            gain = self.m_parameters.get(self.PARAM_GAIN)
            gain_val = 1.0 if gain is None else float(str(gain))  # 0.0 mutes
            return audio_buffer * gain_val
        except Exception:
            raise
        finally:
            pass
