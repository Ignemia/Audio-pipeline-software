"""Owns the master (virtual-input destination) and server-monitor hardware output streams."""

from typing import Any

import numpy as np

from src.audio.hardware_output_stream_service import HardwareOutputStreamService
from src.audio.i_audio_stream_factory import IAudioStreamFactory
from src.audio.i_output_block_sink import IOutputBlockSink
from src.audio.output_sink_json_keys import OutputSinkJsonKeys
from src.audio.output_sink_status import OutputSinkStatus


class HardwareOutputBus(IOutputBlockSink):
    """Owns the master destination and server-side monitor output streams (D6: both concurrent)."""

    def __init__(self, stream_factory: IAudioStreamFactory) -> None:
        """Create one output stream service per sink."""
        try:
            self.__m_master: HardwareOutputStreamService = HardwareOutputStreamService(
                stream_factory
            )
            self.__m_monitor: HardwareOutputStreamService = HardwareOutputStreamService(
                stream_factory
            )
        except Exception as exc:
            raise RuntimeError(f"Failed initializing HardwareOutputBus: {exc}") from exc
        finally:
            pass

    def m_get_master(self) -> HardwareOutputStreamService:
        """Return the master-output (virtual input) sink."""
        try:
            return self.__m_master
        except Exception as exc:
            raise RuntimeError("HardwareOutputBus.m_get_master failed") from exc
        finally:
            pass

    def m_get_monitor(self) -> HardwareOutputStreamService:
        """Return the server-side monitor sink."""
        try:
            return self.__m_monitor
        except Exception as exc:
            raise RuntimeError("HardwareOutputBus.m_get_monitor failed") from exc
        finally:
            pass

    def m_push(self, master_block: np.ndarray | None, monitor_block: np.ndarray | None) -> bool:
        """DSP worker: feed both sinks; a None block or inactive sink is skipped."""
        try:
            if master_block is not None:
                self.__m_master.m_push_block(master_block)
            if monitor_block is not None:
                self.__m_monitor.m_push_block(monitor_block)
            return True
        except Exception:
            return False
        finally:
            pass

    def m_close_all(self) -> bool:
        """Close both sinks (engine shutdown)."""
        try:
            master_closed = self.__m_master.m_close()
            monitor_closed = self.__m_monitor.m_close()
            return master_closed and monitor_closed
        except Exception:
            return False
        finally:
            pass

    def m_get_statuses(self) -> dict[str, OutputSinkStatus]:
        """Return both sinks' states under their payload names."""
        try:
            return {
                OutputSinkJsonKeys.MASTER: self.__m_master.m_get_status(),
                OutputSinkJsonKeys.MONITOR: self.__m_monitor.m_get_status(),
            }
        except Exception:
            return {}
        finally:
            pass

    def m_get_status_dict(self) -> dict[str, Any]:
        """Return both sinks' status dictionaries."""
        try:
            return {name: sink.m_to_dict() for name, sink in self.m_get_statuses().items()}
        except Exception:
            return {}
        finally:
            pass
