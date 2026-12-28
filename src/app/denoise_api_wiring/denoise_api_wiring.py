"""Composition helper registering the denoise status route."""

from src.api import ApiRouter, DenoiseController
from src.dsp_core import DenoiseStatus, IDenoiseStatusSource, NodeIds
from src.dsp_graph import AudioGraphService
from src.dsp_inference import InferenceDeviceCatalog, InworldRuntimeProbe
from src.dsp_nodes.denoise import DenoiseConstants, DenoiseHealth


class DenoiseApiWiring:
    """Binds the device list and the Inworld runtime probe to GET /api/denoise/status."""

    @staticmethod
    def s_RetryLoadAndGetNodeStatus(graph: AudioGraphService) -> dict[str, object]:
        """Let the live node retry a missing model, then return its report or "not built"."""
        try:
            node = graph.m_get_node(NodeIds.DENOISE).m_get_data()
            if not isinstance(node, IDenoiseStatusSource):
                return DenoiseStatus(
                    DenoiseHealth.NOT_BUILT.value, DenoiseConstants.MSG_NOT_BUILT
                ).m_to_dict()
            node.m_retry_load_after_download()
            return node.m_publish_denoise_status().m_to_dict()
        except Exception:
            return DenoiseStatus(DenoiseHealth.FAULT.value).m_to_dict()
        finally:
            pass

    @staticmethod
    def s_Register(router: ApiRouter, graph: AudioGraphService) -> bool:
        """Register the route."""
        try:
            controller = DenoiseController(
                InferenceDeviceCatalog(),
                InworldRuntimeProbe.s_Probe,
                lambda: DenoiseApiWiring.s_RetryLoadAndGetNodeStatus(graph),
            )
            return controller.m_register_routes(router)
        except Exception:
            return False
        finally:
            pass
