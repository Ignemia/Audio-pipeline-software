"""Telemetry helper of EqNode."""

from src.dsp_core import NodeTelemetry
from src.dsp_nodes.eq.eq_design import EqDesign
from src.dsp_nodes.eq.eq_telemetry_keys import EqTelemetryKeys


def Eq_Publish_Telemetry(telemetry: NodeTelemetry, design: EqDesign) -> bool:
    """Publish the number of removed regions."""
    try:
        return telemetry.m_set_custom_metric(
            EqTelemetryKeys.REMOVED_REGIONS, float(len(design.m_removed_hz))
        )
    except Exception:
        return False
    finally:
        pass
