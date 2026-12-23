"""Block helpers of DenoiseNode."""

import numpy as np

from src.dsp_core import NodeTelemetry
from src.dsp_math import DryWetMixer, DspUnitConverter, LevelMeter, OnePoleSmoother
from src.dsp_nodes.denoise.denoise_constants import DenoiseConstants as C
from src.dsp_nodes.denoise.denoise_engine_loader import DenoiseEngineLoader
from src.dsp_nodes.denoise.denoise_inference_worker import DenoiseInferenceWorker
from src.dsp_nodes.denoise.denoise_param_keys import DenoiseParamKeys as P
from src.dsp_nodes.denoise.denoise_parameter_config import DenoiseParameterConfig
from src.dsp_nodes.denoise.denoise_telemetry_keys import DenoiseTelemetryKeys as T
from src.dsp_nodes.denoise.enums import DenoiseFailPolicy, DenoiseHealth


def Denoise_Dry_Gain(limit_db: float) -> float:
    """Return how much microphone stays: 10^(-limit/20), and nothing at the maximum."""
    try:
        if limit_db >= C.MAX_LIMIT_DB:
            return 0.0
        return float(DspUnitConverter.s_DbToLinear(-limit_db))
    except Exception:
        return 0.0
    finally:
        pass


def Denoise_Apply_Mix(mixer: DryWetMixer, parameters: dict[str, object], immediate: bool) -> bool:
    """Hand the mix settings to the mixer."""
    try:
        limit = DenoiseParameterConfig.s_Number(parameters, P.LIMIT)
        mixer.m_set_dry_gain(Denoise_Dry_Gain(limit), immediate)
        policy = DenoiseParameterConfig.s_Text(parameters, P.FAIL_POLICY)
        return mixer.m_set_mute(policy == DenoiseFailPolicy.MUTE.value)
    except Exception:
        return False
    finally:
        pass


def Denoise_Reduction_Db(dry: np.ndarray, out: np.ndarray, previous: float) -> float:
    """Return how much quieter the output is than the microphone, smoothed; 0 to 60 dB."""
    try:
        power_in = LevelMeter.s_MeanSquare(dry, dry.shape[0])
        if power_in < C.MIN_POWER:
            return previous
        power_out = max(LevelMeter.s_MeanSquare(out, out.shape[0]), C.MIN_POWER * power_in)
        reduction = float(DspUnitConverter.s_PowerRatioToDb(power_in / power_out))
        reduction = max(0.0, min(C.MAX_LIMIT_DB, reduction))
        return OnePoleSmoother.s_Blend(previous, reduction, C.REDUCTION_SMOOTH)
    except Exception:
        return previous
    finally:
        pass


def Denoise_Play_Without_Engine(
    audio_buffer: np.ndarray, silence: np.ndarray, mixer: DryWetMixer, silent: bool
) -> np.ndarray:
    """Pass the microphone, or silence; the mixer joins the next block to what played here."""
    try:
        if silent:
            silence.fill(0.0)
            mixer.m_hold(0.0)
            return silence
        mixer.m_hold(float(audio_buffer[-1]))
        return audio_buffer
    except Exception:
        return audio_buffer
    finally:
        pass


def Denoise_Get_Health(
    enabled: bool, ready: bool, worker: DenoiseInferenceWorker, loader: DenoiseEngineLoader
) -> DenoiseHealth:
    """Return the state for the panel."""
    try:
        if not enabled:
            return DenoiseHealth.OFF
        return worker.m_get_health() if ready else loader.m_get_idle_health()
    except Exception:
        return DenoiseHealth.FAULT
    finally:
        pass


def Denoise_Publish_Status(
    telemetry: NodeTelemetry, status: dict[str, object]
) -> dict[str, object]:
    """Copy the simple values into the telemetry and return the status unchanged."""
    try:
        for key, value in status.items():
            if isinstance(value, (float, str, bool)):
                telemetry.m_set_custom_metric(f"{T.PREFIX}{key}", value)
        return status
    except Exception:
        return status
    finally:
        pass


def Denoise_Build_Status(
    worker: DenoiseInferenceWorker,
    loader: DenoiseEngineLoader,
    health: DenoiseHealth,
    latency_ms: float,
    reduction_db: float,
) -> dict[str, object]:
    """Return the panel's view: the telemetry names without their prefix, plus the reasons."""
    try:
        choice = loader.m_get_choice()
        monitor = worker.m_get_monitor()
        values: dict[str, object] = {
            T.ENGINE: choice.m_engine_id.value if choice is not None else "",
            T.DEVICE: choice.m_device.m_key if choice is not None else "",
            T.HEALTH: health.value,
            T.INFER_MS: monitor.m_get_busy_ms(),
            T.INFER_P99_MS: monitor.m_get_p99_ms(),
            T.LATE_PERCENT: 100.0 * monitor.m_get_late_ratio(),
            T.LATENCY_MS: latency_ms,
            T.REDUCTION_DB: reduction_db,
        }
        status = {key.removeprefix(T.PREFIX): value for key, value in values.items()}
        crashed = health == DenoiseHealth.FAULT and choice is not None
        status["message"] = C.MSG_CRASHED if crashed else loader.m_get_message()
        status["device_name"] = choice.m_device.m_name if choice is not None else ""
        status["on_game_card"] = loader.m_is_on_game_card()
        status["gpu_priority"] = loader.m_is_priority_on()
        status["gpu_priority_message"] = loader.m_get_priority_message()
        return status
    except Exception as exc:
        raise RuntimeError(f"Denoise status failed: {exc}") from exc
    finally:
        pass
