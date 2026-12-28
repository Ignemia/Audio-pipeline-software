"""State of the Inworld runtime on this computer, whatever its platform."""

from src.dsp_inference.inference_device_catalog import InferenceDeviceCatalog
from src.dsp_inference.inworld_runtime_locator import InworldRuntimeLocator
from src.dsp_inference.inworld_runtime_state import InworldRuntimeState
from src.dsp_inference.mlx_runtime_locator import MlxRuntimeLocator


class InworldRuntimeProbe:
    """A Mac with an Apple chip asks about the MLX files, the rest about the CUDA environment."""

    @staticmethod
    def s_Probe() -> InworldRuntimeState:
        """Return the state of the installed Inworld runtime; unknown when it cannot be read."""
        try:
            apple = InferenceDeviceCatalog.s_IsApple()
            locator = MlxRuntimeLocator() if apple else InworldRuntimeLocator()
            return locator.m_probe().m_get_data() or InworldRuntimeState()
        except Exception:
            return InworldRuntimeState()
        finally:
            pass
