"""Test node with one optional output that carries ten times its input."""

import numpy as np

from src.dsp_core import AudioNode, IMultiOutputNode, OutputPortRole


class ForkProbeNode(AudioNode, IMultiOutputNode):
    """Main output = input; FORMANT_1 = 10 x input, computed only while it has a cable."""

    PORT_GAIN: float = 10.0

    def __init__(self, node_id: str = "fork") -> None:
        """Start without connected ports."""
        try:
            super().__init__(node_id=node_id, name="Fork Probe")
            self.m_active_ports: frozenset[OutputPortRole] = frozenset()
            self.m_port_buffer: np.ndarray = np.zeros(0, dtype=np.float32)
        except Exception:
            raise
        finally:
            pass

    def m_get_extra_output_ports(self) -> tuple[OutputPortRole, ...]:
        """Offer FORMANT_1 only."""
        try:
            return (OutputPortRole.FORMANT_1,)
        except Exception:
            raise
        finally:
            pass

    def m_set_active_ports(self, ports: frozenset[OutputPortRole]) -> bool:
        """Remember the connected ports."""
        try:
            self.m_active_ports = ports
            return True
        except Exception:
            raise
        finally:
            pass

    def m_get_port_buffer(self, port: OutputPortRole, count: int) -> np.ndarray:
        """Return the port stream, or silence while it has no cable."""
        try:
            if port in self.m_active_ports:
                return self.m_port_buffer[:count]
            return np.zeros(count, dtype=np.float32)
        except Exception:
            raise
        finally:
            pass

    def m_process_core(self, audio_buffer: np.ndarray) -> np.ndarray:
        """Pass the input through and fill the optional stream when it is connected."""
        try:
            if self.m_active_ports:
                self.m_port_buffer = audio_buffer * self.PORT_GAIN
            return audio_buffer.copy()
        except Exception:
            raise
        finally:
            pass
