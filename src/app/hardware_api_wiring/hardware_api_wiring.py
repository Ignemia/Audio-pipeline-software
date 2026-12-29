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
    def s_Build(
        graph: INodeGraphView, reader: HardwareFactReader | None = None
    ) -> HardwareReportService:
        """Return the report; nothing is read until the start of the app starts it."""
        try:
            return HardwareReportService(
                reader or HardwareFactReader(),
                lambda: DenoiseApiWiring.s_GetNodeStatus(graph).m_speed_results,
            )
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Register(router: ApiRouter, service: HardwareReportService) -> bool:
        """Register the route of the report."""
        try:
            return HardwareController(service.m_get_report).m_register_routes(router)
        except Exception as exc:
            RuntimeLog.s_Error(LauncherConstants.MSG_API_ROUTES_ERR, exc=exc)
            return False
        finally:
            pass
