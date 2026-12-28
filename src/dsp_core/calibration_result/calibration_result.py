"""Node-agnostic calibration outcome."""


class CalibrationResult:
    """Proposed parameter values keyed by the owning node's own parameter names."""

    def __init__(self, params: dict[str, float]) -> None:
        """Initialize calibration result with a shallow copy of proposed parameters."""
        try:
            self.__m_params: dict[str, float] = dict(params) if params is not None else {}
        except Exception as exc:
            raise ValueError("Invalid calibration params mapping") from exc
        finally:
            pass

    def m_get_params(self) -> dict[str, float]:
        """Return a copy of the proposed parameter name to value map."""
        result: dict[str, float] = {}
        try:
            result = dict(self.__m_params)
            return result
        except Exception:
            return {}
        finally:
            pass
