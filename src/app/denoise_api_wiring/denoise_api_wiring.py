"""Composition helper registering the denoise status route."""

from src.api import ApiRouter, DenoiseController
from src.dsp_inference import GpuAdapterProbe, InworldRuntimeLocator


class DenoiseApiWiring:
    """Binds the adapter probe and the Inworld runtime probe to GET /api/denoise/status."""

    @staticmethod
    def s_Register(router: ApiRouter) -> bool:
        """Register the route."""
        try:
            locator = InworldRuntimeLocator()
            controller = DenoiseController(
                GpuAdapterProbe(), lambda: locator.m_probe().m_get_data() or {}
            )
            return controller.m_register_routes(router)
        except Exception:
            return False
        finally:
            pass
