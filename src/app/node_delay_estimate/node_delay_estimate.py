"""How much later one node makes the voice, split by reason."""

import math
from dataclasses import dataclass, replace
from typing import ClassVar


@dataclass(frozen=True)
class NodeDelayEstimate:
    """One row of the delay list; all times in ms. is_measured: the sound runs."""

    KEY_NODE_ID: ClassVar[str] = "node_id"
    KEY_OWN_MS: ClassVar[str] = "own_ms"
    KEY_WAITING_MS: ClassVar[str] = "waiting_ms"
    KEY_COMPUTING_MS: ClassVar[str] = "computing_ms"
    KEY_TOTAL_MS: ClassVar[str] = "total_ms"
    KEY_IS_MEASURED: ClassVar[str] = "is_measured"

    m_node_id: str
    m_own_ms: float
    m_waiting_ms: float
    m_computing_ms: float
    m_is_measured: bool

    def m_get_total_ms(self) -> float:
        """Return the sum of the three parts."""
        try:
            return self.m_own_ms + self.m_waiting_ms + self.m_computing_ms
        except Exception as exc:
            raise RuntimeError(f"Delay of {self.m_node_id} unavailable") from exc
        finally:
            pass

    def m_is_valid(self) -> bool:
        """Return True when every part is a finite, non-negative time."""
        try:
            parts = (self.m_own_ms, self.m_waiting_ms, self.m_computing_ms)
            return all(math.isfinite(part) and part >= 0.0 for part in parts)
        except Exception:
            return False
        finally:
            pass

    def m_add_device(self, own_ms: float, waiting_ms: float) -> "NodeDelayEstimate":
        """Return a copy that also counts the sound device this node stands for."""
        try:
            return replace(
                self, m_own_ms=self.m_own_ms + own_ms, m_waiting_ms=self.m_waiting_ms + waiting_ms
            )
        except Exception as exc:
            raise RuntimeError(f"Device delay of {self.m_node_id} unavailable") from exc
        finally:
            pass

    def m_to_dict(self) -> dict[str, object]:
        """Serialize to the row that the page reads."""
        try:
            return {
                self.KEY_NODE_ID: self.m_node_id,
                self.KEY_OWN_MS: self.m_own_ms,
                self.KEY_WAITING_MS: self.m_waiting_ms,
                self.KEY_COMPUTING_MS: self.m_computing_ms,
                self.KEY_TOTAL_MS: self.m_get_total_ms(),
                self.KEY_IS_MEASURED: self.m_is_measured,
            }
        except Exception:
            return {}
        finally:
            pass
