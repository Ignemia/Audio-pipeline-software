"""Report and telemetry helpers of EqNode."""

from src.dsp_core import NodeTelemetry
from src.dsp_nodes.eq.eq_design import EqDesign
from src.dsp_nodes.eq.eq_telemetry_keys import EqTelemetryKeys


def Eq_Make_Report(design: EqDesign) -> dict[str, object]:
    """Target and actual response as JSON-ready lists (DSP_SPECIFICATION 8.6)."""
    try:
        return {
            "freqs_hz": design.m_freqs_hz.tolist(),
            "target_db": design.m_target_db.tolist(),
            "response_db": design.m_response_db.tolist(),
            "removed": [
                {"low_hz": float(low), "high_hz": float(high)} for low, high in design.m_removed_hz
            ],
        }
    except Exception as exc:
        raise RuntimeError("Eq_Make_Report failed") from exc
    finally:
        pass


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
