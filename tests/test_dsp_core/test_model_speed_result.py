"""A speed result must stay valid JSON, also when the model failed."""

import json

from src.dsp_core import ModelSpeedResult


def test_a_measured_result_keeps_its_time() -> None:
    """The three values come through unchanged."""
    try:
        result = ModelSpeedResult("dpdfnet2", "cpu", 2.1)
        assert result.m_to_dict() == {"model": "dpdfnet2", "device": "cpu", "p95_ms": 2.1}
    except Exception:
        raise
    finally:
        pass


def test_a_failed_result_is_valid_json() -> None:
    """JSON knows no infinity, so a failed check has no time."""
    try:
        result = ModelSpeedResult("inworld", "cpu", float("inf"))
        assert json.loads(json.dumps(result.m_to_dict(), allow_nan=False))["p95_ms"] is None
    except Exception:
        raise
    finally:
        pass
