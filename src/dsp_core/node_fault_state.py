"""Per-node circuit breaker state used by AudioNode to contain process-time exceptions."""

import time

from src.dsp_core.dsp_error_text import DspErrorText
from src.dsp_core.node_fault_constants import NodeFaultConstants


class NodeFaultState:
    """Counts consecutive process failures of one node and trips (auto-bypasses) it at the limit.

    States follow the circuit-breaker pattern: closed (processing), open (tripped, node skipped)
    and half-open (one trial block after the node's parameters changed; a single failure re-trips).
    No timer is used because a deterministic fault only clears through a parameter change, an
    enable toggle, or an explicit reset. Plain ints only: it is written by the DSP worker and read
    by the HTTP thread without locks.
    """

    def __init__(self, limit: int = NodeFaultConstants.CONSECUTIVE_FAILURE_LIMIT) -> None:
        self._limit: int = limit
        self._consecutive: int = 0
        self._total: int = 0
        self._tripped: bool = False
        self._tripped_version: int = 0
        self._last_error: str = NodeFaultConstants.NO_ERROR_TEXT
        self._last_error_ns: int = NodeFaultConstants.NEVER_NS

    def is_bypassing(self, param_version: int) -> bool:
        """Return True while tripped; a changed param_version re-arms to half-open and returns
        False.
        """
        if not self._tripped:
            return False
        if param_version != self._tripped_version:
            self._tripped = False
            self._consecutive = self._limit - 1
            return False
        return True

    def record_failure(self, exc: BaseException, param_version: int) -> bool:
        """Count one failed block; return True when this failure tripped the breaker."""
        self._consecutive += 1
        self._total += 1
        self._last_error = DspErrorText.format(exc)
        self._last_error_ns = time.monotonic_ns()
        if self._consecutive >= self._limit and not self._tripped:
            self._tripped = True
            self._tripped_version = param_version
            return True
        return False

    def record_success(self) -> bool:
        """Reset the consecutive-failure run after a clean block."""
        if self._consecutive:
            self._consecutive = 0
        return True

    def clear(self) -> bool:
        """Close the breaker on explicit reset; cumulative totals and the last error are kept."""
        self._consecutive = 0
        self._tripped = False
        return True

    def is_tripped(self) -> bool:
        """Return True if the node is currently auto-bypassed (no re-arm side effect)."""
        return self._tripped

    def get_consecutive_failures(self) -> int:
        """Return the current run of consecutive failed blocks."""
        return self._consecutive

    def get_total_failures(self) -> int:
        """Return cumulative failed blocks since construction."""
        return self._total

    def get_last_error(self) -> str:
        """Return the newest bounded error line (empty if none)."""
        return self._last_error

    def get_last_error_ns(self) -> int:
        """Return the monotonic timestamp of the newest error (0 if none)."""
        return self._last_error_ns

    def to_dict(self, node_id: str) -> dict[str, object]:
        """Serialize this breaker for GET /api/state."""
        return {
            NodeFaultConstants.KEY_NODE_ID: node_id,
            NodeFaultConstants.KEY_BYPASSED: self._tripped,
            NodeFaultConstants.KEY_CONSECUTIVE: self._consecutive,
            NodeFaultConstants.KEY_TOTAL: self._total,
            NodeFaultConstants.KEY_LAST_ERROR: self._last_error,
        }
