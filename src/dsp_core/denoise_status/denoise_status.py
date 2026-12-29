"""What the noise removal runs on and how well it keeps up."""

from src.dsp_core.denoise_status_keys import DenoiseStatusKeys
from src.dsp_core.model_speed_result import ModelSpeedResult


class DenoiseStatus:
    """One answer of IDenoiseStatusSource; only the health is needed when nothing runs."""

    __slots__ = (
        "m_health",
        "m_message",
        "m_engine",
        "m_device",
        "m_device_name",
        "m_infer_ms",
        "m_infer_p99_ms",
        "m_late_percent",
        "m_latency_ms",
        "m_reduction_db",
        "m_on_game_card",
        "m_gpu_priority",
        "m_gpu_priority_message",
        "m_restart_problem",
        "m_restart_required",
        "m_asleep",
        "m_speech_gate_first",
        "m_speed_results",
    )

    def __init__(
        self,
        health: str,
        message: str = "",
        engine: str = "",
        device: str = "",
        device_name: str = "",
        infer_ms: float = 0.0,
        infer_p99_ms: float = 0.0,
        late_percent: float = 0.0,
        latency_ms: float = 0.0,
        reduction_db: float = 0.0,
        on_game_card: bool = False,
        gpu_priority: bool = False,
        gpu_priority_message: str = "",
        restart_problem: str = "",
        restart_required: bool = False,
        asleep: bool = False,
        speech_gate_first: bool = False,
        speed_results: tuple[ModelSpeedResult, ...] = (),
    ) -> None:
        """Store the fields; the defaults describe a node that runs nothing."""
        try:
            self.m_health: str = health
            self.m_message: str = message
            self.m_engine: str = engine
            self.m_device: str = device
            self.m_device_name: str = device_name
            self.m_infer_ms: float = infer_ms
            self.m_infer_p99_ms: float = infer_p99_ms
            self.m_late_percent: float = late_percent
            self.m_latency_ms: float = latency_ms
            self.m_reduction_db: float = reduction_db
            self.m_on_game_card: bool = on_game_card
            self.m_gpu_priority: bool = gpu_priority
            self.m_gpu_priority_message: str = gpu_priority_message
            self.m_restart_problem: str = restart_problem
            self.m_restart_required: bool = restart_required
            self.m_asleep: bool = asleep
            self.m_speech_gate_first: bool = speech_gate_first
            self.m_speed_results: tuple[ModelSpeedResult, ...] = speed_results
        except Exception as exc:
            raise ValueError(f"Invalid DenoiseStatus: {exc}") from exc
        finally:
            pass

    def m_to_dict(self) -> dict[str, object]:
        """Serialize to the JSON-safe answer of GET /api/denoise/status."""
        try:
            return {
                DenoiseStatusKeys.HEALTH: self.m_health,
                DenoiseStatusKeys.MESSAGE: self.m_message,
                DenoiseStatusKeys.ENGINE: self.m_engine,
                DenoiseStatusKeys.DEVICE: self.m_device,
                DenoiseStatusKeys.DEVICE_NAME: self.m_device_name,
                DenoiseStatusKeys.INFER_MS: self.m_infer_ms,
                DenoiseStatusKeys.INFER_P99_MS: self.m_infer_p99_ms,
                DenoiseStatusKeys.LATE_PERCENT: self.m_late_percent,
                DenoiseStatusKeys.LATENCY_MS: self.m_latency_ms,
                DenoiseStatusKeys.REDUCTION_DB: self.m_reduction_db,
                DenoiseStatusKeys.ON_GAME_CARD: self.m_on_game_card,
                DenoiseStatusKeys.GPU_PRIORITY: self.m_gpu_priority,
                DenoiseStatusKeys.GPU_PRIORITY_MESSAGE: self.m_gpu_priority_message,
                DenoiseStatusKeys.RESTART_PROBLEM: self.m_restart_problem,
                DenoiseStatusKeys.RESTART_REQUIRED: self.m_restart_required,
                DenoiseStatusKeys.ASLEEP: self.m_asleep,
                DenoiseStatusKeys.SPEECH_GATE_FIRST: self.m_speech_gate_first,
                DenoiseStatusKeys.SPEED_RESULTS: [
                    result.m_to_dict() for result in self.m_speed_results
                ],
            }
        except Exception:
            return {}
        finally:
            pass
