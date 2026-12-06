"""Stateful IIR/accumulator test probe verifying Master vs. Solo isolation and sync."""

import numpy as np

from src.dsp_core import AudioNode, NodeImplementationStatus, ServiceResult


class StatefulAccumulatorProbeNode(AudioNode):
    """Stateful IIR/accumulator test probe verifying Master vs. Solo isolation and sync."""

    def __init__(self, node_id: str, initial_scale: float = 1.0) -> None:
        """Initialize stateful IIR accumulator probe with initial scale."""
        try:
            super().__init__(
                node_id=node_id,
                name="Stateful Probe",
                implementation_status=NodeImplementationStatus.IMPLEMENTED,
            )
            self.__m_state: float = 0.0
            self.__m_scale: float = initial_scale
            self.m_set_parameter("scale", initial_scale)
        except Exception:
            raise
        finally:
            pass

    def m_set_parameter(self, param_name: str, value: object) -> ServiceResult[bool]:
        """Set scale parameter when valid float/int and delegate to base parameter store."""
        try:
            if (
                param_name == "scale"
                and isinstance(value, (int, float))
                and not isinstance(value, bool)
            ):
                self.__m_scale = float(value)
            return super().m_set_parameter(param_name, value)
        except Exception:
            raise
        finally:
            pass

    def m_reset(self) -> bool:
        """Reset accumulator state and base node state."""
        try:
            self.__m_state = 0.0
            return super().m_reset()
        except Exception:
            raise
        finally:
            pass

    def m_create_audition_clone(self) -> AudioNode:
        """Create synchronized audition shadow clone."""
        try:
            clone = StatefulAccumulatorProbeNode(self.m_node_id, initial_scale=self.__m_scale)
            clone.m_sync_from(self)
            return clone
        except Exception:
            raise
        finally:
            pass

    def m_process_core(self, audio_buffer: np.ndarray) -> np.ndarray:
        """Filter input block with leaky integrator scaled by parameter."""
        try:
            out = np.empty_like(audio_buffer, dtype=np.float32)
            for idx, sample in enumerate(audio_buffer):
                self.__m_state = 0.9 * self.__m_state + 0.1 * float(sample) * self.__m_scale
                out[idx] = np.float32(self.__m_state)
            self.m_telemetry.m_set_custom_metric("accumulator_state", self.__m_state)
            self.m_telemetry.m_set_custom_metric("scale", self.__m_scale)
            return out
        except Exception:
            raise
        finally:
            pass
