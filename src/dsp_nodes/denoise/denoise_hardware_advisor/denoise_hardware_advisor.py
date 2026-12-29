"""Preselects a model for a device, and says which free device is worth a try."""

from src.dsp_inference import (
    InferenceConstants,
    InferenceDevice,
    InferenceDeviceInfo,
    InferenceDeviceKey,
)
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
            small_first = DenoiseModelMatrix.FAST_ENHANCER_MODELS
            if device.m_is_game_card:
                return small_first  # no Inworld unasked on the game's card
            larger_first = tuple(reversed(small_first))
            if inworld_usable and DenoiseEngineId.INWORLD in models:
                return (DenoiseEngineId.INWORLD, *larger_first)
            return larger_first
        except Exception:
            return ()
        finally:
            pass

    @staticmethod
    def s_Automatic(
        devices: tuple[InferenceDeviceInfo, ...], inworld_usable: bool
    ) -> InferenceDeviceInfo:
        """Return the device the choice "auto" stands for.

        That is the processor, which never competes with a game; on a Mac it is the graphics part,
        once Inworld is installed there.
        """
        try:
            apple = next(
                (item for item in devices if item.m_key == InferenceDeviceKey.APPLE.value), None
            )
            if apple is not None and inworld_usable:
                return apple
            return InferenceDeviceInfo.s_Processor()
        except Exception:
            return InferenceDeviceInfo.s_Processor()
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
