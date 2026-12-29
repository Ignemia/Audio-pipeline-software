"""Master and monitor audio produced for one block."""

import numpy as np

from src.dsp_core import AudioNode


class PipelineBlockOutput:
    """Immutable dual-target DSP output produced for every processed audio block.

    The buffers are the pipeline's work buffers: copy what is needed after the next block.
    """

    def __init__(
        self,
        master_buffer: np.ndarray,
        monitor_buffer: np.ndarray,
        audition_label: str,
        executed_nodes: tuple[AudioNode, ...],
        audition_nodes: tuple[AudioNode, ...] = (),
    ) -> None:
        """Initialize immutable block output buffers and executed node lists."""
        try:
            self.__m_master_buffer: np.ndarray = master_buffer
            self.__m_monitor_buffer: np.ndarray = monitor_buffer
            self.__m_audition_label: str = audition_label
            self.__m_executed_nodes: tuple[AudioNode, ...] = executed_nodes
            self.__m_audition_nodes: tuple[AudioNode, ...] = audition_nodes
        except Exception as exc:
            raise ValueError("Failed to initialize PipelineBlockOutput") from exc
        finally:
            pass

    def m_get_master_buffer(self) -> np.ndarray:
        """Return full DAG processed master audio buffer."""
        try:
            return self.__m_master_buffer
        except Exception:
            return np.empty(0, dtype=np.float32)
        finally:
            pass

    def m_get_monitor_buffer(self) -> np.ndarray:
        """Return auditioned monitor buffer (crossfaded when switching selection)."""
        try:
            return self.__m_monitor_buffer
        except Exception:
            return np.empty(0, dtype=np.float32)
        finally:
            pass

    def m_get_audition_label(self) -> str:
        """Return display label of active audition target."""
        try:
            return self.__m_audition_label
        except Exception:
            return ""
        finally:
            pass

    def m_get_executed_nodes(self) -> tuple[AudioNode, ...]:
        """Return tuple of nodes executed during the master chain."""
        try:
            return self.__m_executed_nodes
        except Exception:
            return ()
        finally:
            pass

    def m_get_audition_nodes(self) -> tuple[AudioNode, ...]:
        """Return tuple of isolated shadow nodes executed for Solo/Multi audition."""
        try:
            return self.__m_audition_nodes
        except Exception:
            return ()
        finally:
            pass

