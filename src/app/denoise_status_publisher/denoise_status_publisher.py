"""Copies what the noise removal does into its telemetry, once a second."""

from src.app.denoise_node_lookup import DenoiseNodeLookup
from src.common import PeriodicWorker
from src.diagnostics import FirstErrorLog, RuntimeEventCategory
from src.dsp_core import ServiceResult
from src.dsp_nodes.denoise import DenoiseTelemetryKeys


class DenoiseStatusPublisher:
    """The telemetry and the debug trace show current figures, also while no page asks for them.

    The figures are not made on the audio thread: that would cost it time in every block.
    """

    THREAD_NAME: str = "SimplyVoiceDenoiseStatus"
    INTERVAL_S: float = 1.0
    STOP_TIMEOUT_S: float = 2.0
    MSG_FAILED: str = "The figures of the noise removal could not be published"

    def __init__(self, nodes: DenoiseNodeLookup) -> None:
        """nodes finds the live denoise node; without one nothing is published."""
        try:
            self.__m_nodes: DenoiseNodeLookup = nodes
            self.__m_errors: FirstErrorLog = FirstErrorLog(RuntimeEventCategory.DSP)
            self.__m_thread: PeriodicWorker = PeriodicWorker(
                self.THREAD_NAME, self.INTERVAL_S, self.m_publish
            )
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize DenoiseStatusPublisher: {exc}") from exc
        finally:
            pass

    def m_start(self) -> ServiceResult[bool]:
        """Publish once a second from now on."""
        try:
            return self.__m_thread.m_start()
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), data=False)
        finally:
            pass

    def m_stop(self) -> ServiceResult[bool]:
        """End the thread; an error when it did not end in time."""
        try:
            return self.__m_thread.m_stop(self.STOP_TIMEOUT_S)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), data=False)
        finally:
            pass

    def m_publish(self) -> bool:
        """Copy the simple values of the present status into the telemetry of the node."""
        try:
            node, source = self.__m_nodes.m_get_node(), self.__m_nodes.m_get_status_source()
            if node is None or source is None:
                return False
            telemetry = node.m_get_telemetry()
            for key, value in source.m_get_denoise_status().m_to_dict().items():
                if isinstance(value, (float, str, bool)):
                    telemetry.m_set_custom_metric(f"{DenoiseTelemetryKeys.PREFIX}{key}", value)
            return True
        except Exception as exc:
            self.__m_errors.m_report(self.MSG_FAILED, exc)
            return False
        finally:
            pass
