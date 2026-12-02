"""Node-agnostic calibration outcome."""


class CalibrationResult:
    """Proposed parameter values keyed by the owning node's own parameter names."""

    def __init__(self, params: dict) -> None:
        self._params: dict = dict(params)

    def get_params(self) -> dict:
        """Return a copy of the proposed parameter name to value map."""
        return dict(self._params)
