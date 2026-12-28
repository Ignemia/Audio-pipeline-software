"""Turns the state of the worker and the loader into telemetry and the panel's status."""

from src.dsp_core import DenoiseStatus, NodeTelemetry
from src.dsp_nodes.denoise.denoise_constants import DenoiseConstants
from src.dsp_nodes.denoise.denoise_engine_loader import DenoiseEngineLoader
from src.dsp_nodes.denoise.denoise_inference_worker import DenoiseInferenceWorker
from src.dsp_nodes.denoise.denoise_priority_controller import DenoisePriorityController
from src.dsp_nodes.denoise.denoise_telemetry_keys import DenoiseTelemetryKeys
from src.dsp_nodes.denoise.enums import DenoiseHealth


class DenoiseStatusReporter:
    """Never changes what runs."""

    def __init__(
        self,
        worker: DenoiseInferenceWorker,
        loader: DenoiseEngineLoader,
        priority: DenoisePriorityController,
    ) -> None:
        """Bind the parts that know what runs."""
        try:
            self.__m_worker: DenoiseInferenceWorker = worker
            self.__m_loader: DenoiseEngineLoader = loader
            self.__m_priority: DenoisePriorityController = priority
            self.__m_restart_problem: str = ""
        except Exception as exc:
            raise RuntimeError("Failed to initialize DenoiseStatusReporter") from exc
        finally:
            pass

    def m_set_restart_problem(self, message: str) -> bool:
        """Keep why a needed restart did not happen, for the next status."""
        try:
            self.__m_restart_problem = message
            return True
        except Exception:
            return False
        finally:
            pass

    def m_publish_block(self, telemetry: NodeTelemetry, reduction_db: float) -> bool:
        """Audio thread: the two values that change with every block."""
        try:
            telemetry.m_set_custom_metric(
                DenoiseTelemetryKeys.HEALTH, self.__m_worker.m_get_health().value
            )
            telemetry.m_set_custom_metric(DenoiseTelemetryKeys.REDUCTION_DB, reduction_db)
            return True
        except Exception:
            return False
        finally:
            pass

    def m_get_health(self, enabled: bool, ready: bool) -> DenoiseHealth:
        """Return the state for the panel."""
        try:
            if not enabled:
                return DenoiseHealth.OFF
            return self.__m_worker.m_get_health() if ready else self.__m_loader.m_get_idle_health()
        except Exception:
            return DenoiseHealth.FAULT
        finally:
            pass

    def m_build(
        self, health: DenoiseHealth, latency_ms: float, reduction_db: float
    ) -> DenoiseStatus:
        """Return the panel's view of the loader and the worker, with the reasons."""
        try:
            loader = self.__m_loader
            choice = loader.m_get_choice()
            monitor = self.__m_worker.m_get_monitor()
            crashed = health == DenoiseHealth.FAULT and choice is not None
            return DenoiseStatus(
                health.value,
                message=DenoiseConstants.MSG_CRASHED if crashed else loader.m_get_message(),
                engine=choice.m_engine_id.value if choice is not None else "",
                device=choice.m_device.m_key if choice is not None else "",
                device_name=choice.m_device.m_name if choice is not None else "",
                infer_ms=monitor.m_get_busy_ms(),
                infer_p99_ms=monitor.m_get_p99_ms(),
                late_percent=100.0 * monitor.m_get_late_ratio(),
                latency_ms=latency_ms,
                reduction_db=reduction_db,
                on_game_card=loader.m_is_on_game_card(),
                gpu_priority=self.__m_priority.m_is_on(),
                gpu_priority_message=self.__m_priority.m_get_message(),
                restart_problem=self.__m_restart_problem,
            )
        except Exception as exc:
            raise RuntimeError(f"Denoise status failed: {exc}") from exc
        finally:
            pass

    def m_publish(self, telemetry: NodeTelemetry, status: DenoiseStatus) -> DenoiseStatus:
        """Copy the simple values into the telemetry and return the status unchanged."""
        try:
            for key, value in status.m_to_dict().items():
                if isinstance(value, (float, str, bool)):
                    telemetry.m_set_custom_metric(f"{DenoiseTelemetryKeys.PREFIX}{key}", value)
            return status
        except Exception:
            return status
        finally:
            pass
