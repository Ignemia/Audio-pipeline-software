"""Says whether a model is too heavy for the part it would run on."""

import math

from src.dsp_core import ModelSpeedResult
from src.dsp_inference import (
    GpuVendor,
    InferenceConstants,
    InferenceDevice,
    InferenceDeviceInfo,
)
from src.dsp_nodes.denoise import DenoiseConstants, DenoiseEngineId
from src.hardware.enums import FigureBasis, ModelFit
from src.hardware.hardware_constants import HardwareConstants
from src.hardware.model_fit_result import ModelFitResult


class ModelFitJudge:
    """A measured speed always wins over the guess (plan, section 5.2)."""

    @staticmethod
    def s_Judge(
        model: str,
        device: InferenceDeviceInfo,
        fast_cores: int,
        speeds: tuple[ModelSpeedResult, ...],
    ) -> ModelFitResult:
        """Judge one model on one device; the newest measurement stands last in speeds."""
        try:
            for speed in reversed(speeds):
                if (speed.m_model, speed.m_device) == (model, device.m_key):
                    if not math.isfinite(speed.m_p95_ms):
                        # the check failed, so the speed is unknown: nothing against the parts
                        return ModelFitResult(
                            model, device.m_key, ModelFit.FAILED, FigureBasis.MEASURED
                        )
                    fit = ModelFitJudge.c_FitOf(speed.m_p95_ms)
                    return ModelFitResult(
                        model, device.m_key, fit, FigureBasis.MEASURED, speed.m_p95_ms
                    )
            guess = ModelFitJudge.c_Guess(model, device, fast_cores)
            basis = FigureBasis.NONE if guess == ModelFit.UNKNOWN else FigureBasis.GUESSED
            return ModelFitResult(model, device.m_key, guess, basis)
        except Exception:
            return ModelFitResult(model, device.m_key)
        finally:
            pass

    @staticmethod
    def c_FitOf(p95_ms: float) -> ModelFit:
        """Compare a time per hop with the time there is."""
        try:
            if p95_ms <= HardwareConstants.COMFORT_P95_MS:
                return ModelFit.GOOD
            is_in_time = p95_ms <= DenoiseConstants.SPEED_LIMIT_P95_MS
            return ModelFit.TIGHT if is_in_time else ModelFit.TOO_SLOW
        except Exception:
            return ModelFit.UNKNOWN
        finally:
            pass

    @staticmethod
    def c_Guess(model: str, device: InferenceDeviceInfo, fast_cores: int) -> ModelFit:
        """Guess from the number of fast cores, or from the kind and memory of a card."""
        try:
            if device.m_kind == InferenceDevice.CPU:
                if fast_cores <= 0:
                    return ModelFit.UNKNOWN
                is_large = model == DenoiseEngineId.DPDFNET_8
                if fast_cores < HardwareConstants.MIN_FAST_CORES:
                    return ModelFit.TOO_SLOW if is_large else ModelFit.TIGHT
                is_many = fast_cores >= HardwareConstants.MANY_FAST_CORES
                return ModelFit.TIGHT if is_large and not is_many else ModelFit.GOOD
            if device.m_kind != InferenceDevice.DIRECTML:
                return ModelFit.UNKNOWN
            if model == DenoiseEngineId.INWORLD:
                large_mb = HardwareConstants.LARGE_CARD_GB * HardwareConstants.MB_PER_GB
                is_enough = (
                    device.m_vendor == GpuVendor.NVIDIA
                    and device.m_memory_mb >= large_mb * HardwareConstants.USABLE_CARD_SHARE
                )
                return ModelFit.GOOD if is_enough and not device.m_is_game_card else ModelFit.TIGHT
            is_separate = device.m_memory_mb >= InferenceConstants.SEPARATE_CARD_MB
            is_light = model == DenoiseEngineId.FASTENHANCER_S
            return ModelFit.GOOD if is_separate or is_light else ModelFit.TIGHT
        except Exception:
            return ModelFit.UNKNOWN
        finally:
            pass
