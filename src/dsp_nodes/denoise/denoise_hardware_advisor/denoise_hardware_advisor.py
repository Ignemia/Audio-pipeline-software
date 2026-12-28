"""Preselects a model for a device, and says which free device is worth a try."""

from src.dsp_inference import InferenceConstants, InferenceDevice, InferenceDeviceInfo
from src.dsp_nodes.denoise.denoise_model_matrix import DenoiseModelMatrix
from src.dsp_nodes.denoise.enums import DenoiseEngineId


class DenoiseHardwareAdvisor:
    """Preselection per device: docs/plans/m16_people_first_denoise_plan.md, section 2."""

    @staticmethod
    def s_Order(device: InferenceDeviceInfo, inworld_usable: bool) -> tuple[DenoiseEngineId, ...]:
        """Return the models of a device, the preselected one first."""
        try:
            models = DenoiseModelMatrix.s_ModelsFor(device)
            if device.m_kind in (InferenceDevice.CPU, InferenceDevice.APPLE_GPU):
                return models
            small_model = DenoiseEngineId.FASTENHANCER_S
            medium_model = DenoiseEngineId.FASTENHANCER_M
            if device.m_is_game_card:
                return (small_model, medium_model)  # no Inworld unasked on the game's card
            if inworld_usable and DenoiseEngineId.INWORLD in models:
                return (DenoiseEngineId.INWORLD, medium_model, small_model)
            return (medium_model, small_model)
        except Exception:
            return ()
        finally:
            pass

    @staticmethod
    def s_Recommend(devices: tuple[InferenceDeviceInfo, ...]) -> InferenceDeviceInfo | None:
        """Return a free second graphics card or an NPU; None when the processor is the answer."""
        try:
            cards = [
                item
                for item in devices
                if item.m_is_graphics()
                and not item.m_is_game_card
                and item.m_memory_mb >= InferenceConstants.SEPARATE_CARD_MB
            ]
            if cards:
                return max(cards, key=lambda item: item.m_memory_mb)
            return next((item for item in devices if item.m_kind == InferenceDevice.NPU), None)
        except Exception:
            return None
        finally:
            pass
