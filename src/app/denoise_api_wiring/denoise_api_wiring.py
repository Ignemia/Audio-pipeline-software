"""Composition helper registering the denoise status route."""

from src.api import ApiRouter, DenoiseController
from src.dsp_core import IFixedModelNode
from src.dsp_graph import AudioGraphService
from src.dsp_inference import InferenceDeviceCatalog, InworldRuntimeLocator


class DenoiseApiWiring:
    """Binds the device list and the Inworld runtime probe to GET /api/denoise/status."""

    NODE_ID: str = "denoise"

    @staticmethod
    def s_GetNodeStatus(graph: AudioGraphService) -> dict[str, object]:
        """Return what the live node reports."""
        try:
            node = graph.m_get_node(DenoiseApiWiring.NODE_ID).m_get_data()
            return node.m_get_denoise_status() if isinstance(node, IFixedModelNode) else {}
        except Exception:
            return {"health": "fault", "message": ""}
        finally:
            pass

    @staticmethod
    def s_Register(router: ApiRouter, graph: AudioGraphService) -> bool:
        """Register the route."""
        try:
            locator = InworldRuntimeLocator()
            controller = DenoiseController(
                InferenceDeviceCatalog(),
                lambda: locator.m_probe().m_get_data() or {},
                lambda: DenoiseApiWiring.s_GetNodeStatus(graph),
            )
            return controller.m_register_routes(router)
        except Exception:
            return False
        finally:
            pass
