"""Composition helper registering the denoise status route."""

from src.api import ApiRouter, DenoiseController
from src.dsp_core import IDenoiseStatusSource
from src.dsp_graph import AudioGraphService
from src.dsp_inference import InferenceDeviceCatalog, InworldRuntimeProbe


class DenoiseApiWiring:
    """Binds the device list and the Inworld runtime probe to GET /api/denoise/status."""

    NODE_ID: str = "denoise"

    @staticmethod
    def s_GetNodeStatus(graph: AudioGraphService) -> dict[str, object]:
        """Let the live node retry a missing model, then return its report."""
        try:
            node = graph.m_get_node(DenoiseApiWiring.NODE_ID).m_get_data()
            if not isinstance(node, IDenoiseStatusSource):
                return {}
            node.m_retry_load_after_download()
            return node.m_publish_denoise_status()
        except Exception:
            return {"health": "fault", "message": ""}
        finally:
            pass

    @staticmethod
    def s_Register(router: ApiRouter, graph: AudioGraphService) -> bool:
        """Register the route."""
        try:
            controller = DenoiseController(
                InferenceDeviceCatalog(),
                InworldRuntimeProbe.s_Probe,
                lambda: DenoiseApiWiring.s_GetNodeStatus(graph),
            )
            return controller.m_register_routes(router)
        except Exception:
            return False
        finally:
            pass
