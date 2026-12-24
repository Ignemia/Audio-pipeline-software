"""State of the Inworld runtime on this computer, whatever its platform."""

import sys

from src.dsp_inference.inworld_runtime_locator import InworldRuntimeLocator
from src.dsp_inference.mlx_runtime_locator import MlxRuntimeLocator


class InworldRuntimeProbe:
    """A Mac asks about the MLX files, everything else about the CUDA environment."""

    @staticmethod
    def s_Probe() -> dict[str, object]:
        """Return the state of the installed Inworld runtime; empty when it cannot be read."""
        try:
            locator = MlxRuntimeLocator() if sys.platform == "darwin" else InworldRuntimeLocator()
            return locator.m_probe().m_get_data() or {}
        except Exception:
            return {}
        finally:
            pass
