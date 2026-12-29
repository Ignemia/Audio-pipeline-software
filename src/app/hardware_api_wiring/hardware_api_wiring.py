"""Composition helper for the report about the parts of this computer."""

from src.api import ApiRouter, HardwareController
from src.app.denoise_api_wiring import DenoiseApiWiring
from src.app.launcher_constants import LauncherConstants
from src.diagnostics import RuntimeLog
from src.dsp_graph import INodeGraphView
from src.hardware import HardwareFactReader, HardwareReportService


class HardwareApiWiring:
    """Binds the measured speeds of AI Denoise to GET /api/hardware."""

    @staticmethod
    def s_Register(router: ApiRouter, graph: INodeGraphView) -> bool:
        """Start reading the parts in the background and register the route."""
        try:
            service = HardwareReportService(
                HardwareFactReader(),
                lambda: DenoiseApiWiring.s_GetNodeStatus(graph).m_speed_results,
            )
            started = service.m_start()
            if started.m_is_err():
                RuntimeLog.s_Error(started.m_get_message())
            return HardwareController(service.m_get_report).m_register_routes(router)
        except Exception as exc:
            RuntimeLog.s_Error(LauncherConstants.MSG_API_ROUTES_ERR, exc=exc)
            return False
        finally:
            pass
