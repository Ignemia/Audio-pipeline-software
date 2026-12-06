"""Per-node circuit breaker state used by AudioNode to contain process-time exceptions."""

import time

from src.dsp_core.dsp_error_text import DspErrorText
from src.dsp_core.node_fault_constants import NodeFaultConstants


class NodeFaultState:
    """Counts consecutive process failures of one node and trips it at the limit."""

    def __init__(self, limit: int = NodeFaultConstants.CONSECUTIVE_FAILURE_LIMIT) -> None:
        """Initialize circuit breaker state with consecutive failure threshold."""
        try:
            self.__m_limit: int = limit
            self.__m_consecutive: int = 0
            self.__m_total: int = 0
            self.__m_tripped: bool = False
            self.__m_tripped_version: int = 0
            self.__m_last_error: str = NodeFaultConstants.NO_ERROR_TEXT
            self.__m_last_error_ns: int = NodeFaultConstants.NEVER_NS
        except Exception as exc:
            raise ValueError("Failed to initialize NodeFaultState") from exc
        finally:
            pass

    def m_is_bypassing(self, param_version: int) -> bool:
        """Return True while tripped; a changed param_version re-arms to half-open."""
        bypassing: bool = False
        try:
            if not self.__m_tripped:
                return False
            if param_version != self.__m_tripped_version:
                self.__m_tripped = False
                self.__m_consecutive = self.__m_limit - 1
                return False
            bypassing = True
            return bypassing
        except Exception:
            return False
        finally:
            pass

    def m_record_failure(self, exc: BaseException, param_version: int) -> bool:
        """Count one failed block; return True when this failure tripped the breaker."""
        tripped_now: bool = False
        try:
            self.__m_consecutive += 1
            self.__m_total += 1
            self.__m_last_error = DspErrorText.s_Format(exc)
            self.__m_last_error_ns = time.monotonic_ns()
            if self.__m_consecutive >= self.__m_limit and not self.__m_tripped:
                self.__m_tripped = True
                self.__m_tripped_version = param_version
                tripped_now = True
                return tripped_now
            return False
        except Exception:
            return False
        finally:
            pass

    def m_record_success(self) -> bool:
        """Reset the consecutive-failure run after a clean block."""
        try:
            if self.__m_consecutive:
                self.__m_consecutive = 0
            return True
        except Exception:
            return False
        finally:
            pass

    def m_clear(self) -> bool:
        """Close the breaker on explicit reset; totals and last error are preserved."""
        try:
            self.__m_consecutive = 0
            self.__m_tripped = False
            return True
        except Exception:
            return False
        finally:
            pass

    def m_is_tripped(self) -> bool:
        """Return True if the node is currently auto-bypassed."""
        try:
            return self.__m_tripped
        except Exception:
            return False
        finally:
            pass

    def m_get_consecutive_failures(self) -> int:
        """Return the current run of consecutive failed blocks."""
        try:
            return self.__m_consecutive
        except Exception:
            return 0
        finally:
            pass

    def m_get_total_failures(self) -> int:
        """Return cumulative failed blocks since construction."""
        try:
            return self.__m_total
        except Exception:
            return 0
        finally:
            pass

    def m_get_last_error(self) -> str:
        """Return the newest bounded error line (empty if none)."""
        try:
            return self.__m_last_error
        except Exception:
            return NodeFaultConstants.NO_ERROR_TEXT
        finally:
            pass

    def m_get_last_error_ns(self) -> int:
        """Return the monotonic timestamp of the newest error (0 if none)."""
        try:
            return self.__m_last_error_ns
        except Exception:
            return NodeFaultConstants.NEVER_NS
        finally:
            pass

    def m_to_dict(self, node_id: str) -> dict[str, object]:
        """Serialize this breaker for GET /api/state."""
        out: dict[str, object] = {}
        try:
            out = {
                NodeFaultConstants.KEY_NODE_ID: node_id,
                NodeFaultConstants.KEY_BYPASSED: self.__m_tripped,
                NodeFaultConstants.KEY_CONSECUTIVE: self.__m_consecutive,
                NodeFaultConstants.KEY_TOTAL: self.__m_total,
                NodeFaultConstants.KEY_LAST_ERROR: self.__m_last_error,
            }
            return out
        except Exception:
            return {}
        finally:
            pass
