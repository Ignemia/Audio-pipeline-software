"""Which models may run where. A pair that is not listed is never offered."""

from src.dsp_inference import GpuVendor, InferenceDevice, InferenceDeviceInfo
from src.dsp_nodes.denoise.enums import DenoiseEngineId


class DenoiseModelMatrix:
    """Decided on 2026-12-22: DPDFNet stays on the processor, because it fills graphics cards."""

    PROCESSOR_MODELS: tuple[DenoiseEngineId, ...] = (
        DenoiseEngineId.DPDFNET_8,
        DenoiseEngineId.DPDFNET_2,
    )

    @staticmethod
    def s_ModelsFor(device: InferenceDeviceInfo) -> tuple[DenoiseEngineId, ...]:
        """Return the models of a device in display order."""
        try:
            fast_enhancer_models = (DenoiseEngineId.FASTENHANCER_S, DenoiseEngineId.FASTENHANCER_M)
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
