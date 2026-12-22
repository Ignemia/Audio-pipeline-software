"""Preselects a model for a device, and says which free device is worth a try."""

from src.dsp_inference import InferenceConstants, InferenceDevice, InferenceDeviceInfo
from src.dsp_nodes.denoise.denoise_model_matrix import DenoiseModelMatrix
from src.dsp_nodes.denoise.enums import DenoiseEngineId


class DenoiseHardwareAdvisor:
    """The per-device preselection of the plan's section 2."""

    @staticmethod
    def s_IsInworldUsable(runtime: dict[str, object]) -> bool:
        """Return True when the separate Inworld runtime is installed and healthy."""
        try:
            return bool(runtime.get("installed")) and not runtime.get("reason")
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def s_Order(device: InferenceDeviceInfo, inworld_usable: bool) -> tuple[DenoiseEngineId, ...]:
        """Return the models of a device, the preselected one first."""
        try:
            models = DenoiseModelMatrix.s_ModelsFor(device)
            if device.m_kind in (InferenceDevice.CPU, InferenceDevice.APPLE_GPU):
                return models
            small, medium = DenoiseEngineId.FASTENHANCER_S, DenoiseEngineId.FASTENHANCER_M
            if device.m_is_game_card:
                return (small, medium)  # Inworld on the card of the game only when asked for
            if inworld_usable and DenoiseEngineId.INWORLD in models:
                return (DenoiseEngineId.INWORLD, medium, small)
            return (medium, small)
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
