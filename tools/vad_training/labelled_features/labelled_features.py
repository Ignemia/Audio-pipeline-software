"""Features and labels the trainer learns from: one dataset item or a stacked batch."""

from typing import Any


class LabelledFeatures:
    """An item holds arrays [T, 64] and [T, 2]; a batch holds tensors [B, 64, T] and [B, 2, T]."""

    __slots__ = ("m_features", "m_labels")

    def __init__(self, features: Any, labels: Any) -> None:
        """Store the pair."""
        try:
            self.m_features: Any = features
            self.m_labels: Any = labels
        except Exception as exc:
            raise ValueError(f"Invalid LabelledFeatures: {exc}") from exc
        finally:
            pass
