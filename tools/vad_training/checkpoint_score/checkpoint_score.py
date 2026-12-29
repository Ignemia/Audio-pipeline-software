"""The loss one epoch is judged by when VadTrainer picks the model to keep."""

import numpy as np

from tools.vad_training.enums import CheckpointBasis


class CheckpointScore:
    """A loss and what it was measured on."""

    __slots__ = ("m_basis", "m_loss")

    def __init__(
        self, basis: CheckpointBasis = CheckpointBasis.NONE, loss: float = float("inf")
    ) -> None:
        """Store the score; without arguments it is the score that no epoch has reached yet."""
        try:
            self.m_basis: CheckpointBasis = basis
            self.m_loss: float = loss
        except Exception as exc:
            raise ValueError(f"Invalid CheckpointScore: {exc}") from exc
        finally:
            pass

    def m_beats(self, other: "CheckpointScore") -> bool:
        """True for a finite loss on a stronger basis, or no higher than other's on the same."""
        try:
            own = (self.m_basis, self.m_loss)
            return bool(np.isfinite(self.m_loss)) and own <= (other.m_basis, other.m_loss)
        except Exception:
            return False
        finally:
            pass
