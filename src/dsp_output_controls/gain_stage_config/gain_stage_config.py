"""Bounds, default smoothing, and error messages for one GainStage."""


class GainStageConfig:
    """Configuration descriptor for GainStage."""

    def __init__(
        self,
        min_db: float,
        max_db: float,
        default_smooth_ms: float,
        max_smooth_ms: float,
        invalid_gain_message: str,
        invalid_smooth_message: str,
    ) -> None:
        """Initialize GainStage bounds and error messages."""
        try:
            self.m_min_db: float = min_db
            self.m_max_db: float = max_db
            self.m_default_smooth_ms: float = default_smooth_ms
            self.m_max_smooth_ms: float = max_smooth_ms
            self.m_invalid_gain_message: str = invalid_gain_message
            self.m_invalid_smooth_message: str = invalid_smooth_message
        except Exception as exc:
            raise ValueError("Failed to initialize GainStageConfig") from exc
        finally:
            pass
