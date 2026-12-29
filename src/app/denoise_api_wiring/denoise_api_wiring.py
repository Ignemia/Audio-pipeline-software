"""Composition helper for the denoise status route and the load after a model download."""

from src.api import ApiRouter, DenoiseController
from src.app.denoise_node_lookup import DenoiseNodeLookup
from src.app.launcher_constants import LauncherConstants
from src.diagnostics import RuntimeLog
from src.dsp_core import DenoiseStatus, ServiceResult, StatusCode
from src.dsp_graph import INodeGraphView
from src.dsp_inference import InferenceDeviceCatalog, InworldRuntimeProbe
from src.dsp_nodes.denoise import DenoiseConstants, DenoiseHealth


class DenoiseApiWiring:
    """Binds the device list and the Inworld runtime probe to GET /api/denoise/status."""

    @staticmethod
    def s_LoadAfterDownload(graph: INodeGraphView) -> ServiceResult[bool]:
        """Download thread: let the live node load the model that it missed so far.

        An error without a message: nothing waited for this model, which is no fault.
        """
        try:
            node = DenoiseNodeLookup(graph).m_get_status_source()
            if node is None or not node.m_retry_load_after_download():
                return ServiceResult.s_Err("", StatusCode.NOT_FOUND, False)
            return ServiceResult.s_Ok(True)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass

    @staticmethod
    def s_GetNodeStatus(graph: INodeGraphView) -> DenoiseStatus:
        """Return the report of the live node, or "not built"."""
        try:
            node = DenoiseNodeLookup(graph).m_get_status_source()
            if node is None:
                return DenoiseStatus(
                    DenoiseHealth.NOT_BUILT.value, DenoiseConstants.MSG_NOT_BUILT
                )
            return node.m_publish_denoise_status()
        except Exception:
            return DenoiseStatus(DenoiseHealth.FAULT.value)
        finally:
            pass

    @staticmethod
    def s_Register(router: ApiRouter, graph: INodeGraphView) -> bool:
        """Register the route."""
        try:
            controller = DenoiseController(
                InferenceDeviceCatalog(),
                InworldRuntimeProbe.s_Probe,
                lambda: DenoiseApiWiring.s_GetNodeStatus(graph),
            )
            return controller.m_register_routes(router)
        except Exception as exc:
            RuntimeLog.s_Error(LauncherConstants.MSG_API_ROUTES_ERR, exc=exc)
            return False
        finally:
            pass
