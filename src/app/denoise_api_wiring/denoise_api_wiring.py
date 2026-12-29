"""Composition helper registering the denoise status route."""

from src.api import ApiRouter, DenoiseController
from src.app.denoise_node_lookup import DenoiseNodeLookup
from src.app.launcher_constants import LauncherConstants
from src.diagnostics import RuntimeLog
from src.dsp_core import DenoiseStatus
from src.dsp_graph import INodeGraphView
from src.dsp_inference import InferenceDeviceCatalog, InworldRuntimeProbe
from src.dsp_nodes.denoise import DenoiseConstants, DenoiseHealth


class DenoiseApiWiring:
    """Binds the device list and the Inworld runtime probe to GET /api/denoise/status."""

    @staticmethod
    def s_RetryLoadAndGetNodeStatus(graph: INodeGraphView) -> dict[str, object]:
        """Let the live node retry a missing model, then return its report or "not built"."""
        try:
            node = DenoiseNodeLookup(graph).m_get_status_source()
            if node is None:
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
    def s_Register(router: ApiRouter, graph: INodeGraphView) -> bool:
        """Register the route."""
        try:
            controller = DenoiseController(
                InferenceDeviceCatalog(),
                InworldRuntimeProbe.s_Probe,
                lambda: DenoiseApiWiring.s_RetryLoadAndGetNodeStatus(graph),
            )
            return controller.m_register_routes(router)
        except Exception as exc:
            RuntimeLog.s_Error(LauncherConstants.MSG_API_ROUTES_ERR, exc=exc)
            return False
        finally:
            pass
