"""Which models may run where. A pair that is not listed is never offered."""

from src.dsp_inference import GpuVendor, InferenceDevice, InferenceDeviceInfo
from src.dsp_nodes.denoise.denoise_constants import DenoiseConstants
from src.dsp_nodes.denoise.enums import DenoiseEngineId


class DenoiseModelMatrix:
    """Decided on 2026-12-22: DPDFNet stays on the processor, because it fills graphics cards."""

    PROCESSOR_MODELS: tuple[DenoiseEngineId, ...] = tuple(
        engine for engine, facts in DenoiseConstants.MODELS.items() if facts.m_is_processor_only
    )
    FAST_ENHANCER_MODELS: tuple[DenoiseEngineId, ...] = tuple(
        engine for engine, facts in DenoiseConstants.MODELS.items() if facts.m_hop_samples
    )

    @staticmethod
    def s_ModelsFor(device: InferenceDeviceInfo) -> tuple[DenoiseEngineId, ...]:
        """Return the models of a device in display order."""
        try:
            fast_enhancer_models = DenoiseModelMatrix.FAST_ENHANCER_MODELS
            if device.m_kind == InferenceDevice.CPU:
                return DenoiseModelMatrix.PROCESSOR_MODELS
            if device.m_kind == InferenceDevice.APPLE_GPU:
                return (DenoiseEngineId.INWORLD,)
            if device.m_kind == InferenceDevice.DIRECTML and device.m_vendor == GpuVendor.NVIDIA:
                return (*fast_enhancer_models, DenoiseEngineId.INWORLD)
            return fast_enhancer_models
        except Exception:
            return ()
        finally:
            pass

    @staticmethod
    def s_IsProcessorModel(engine: str) -> bool:
        """Return True for the models that only run on the processor."""
        try:
            return engine in DenoiseModelMatrix.PROCESSOR_MODELS
        except Exception:
            return False
        finally:
            pass
