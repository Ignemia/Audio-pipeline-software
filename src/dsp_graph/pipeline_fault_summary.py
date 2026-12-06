"""Point-in-time summary of node fault containment across the registered graph nodes."""

from collections.abc import Iterable

from src.dsp_core import AudioNode, NodeFaultConstants


class PipelineFaultSummary:
    """Aggregates NodeFaultState of every node: totals, newest error, tripped and failing ids."""

    def __init__(self, nodes: Iterable[AudioNode]) -> None:
        self._total_failures: int = 0
        self._last_error: str = NodeFaultConstants.NO_ERROR_TEXT
        self._last_error_ns: int = NodeFaultConstants.NEVER_NS
        self._bypassed_ids: list[str] = []
        self._failing_ids: list[str] = []
        self._faulted_nodes: list[dict[str, object]] = []
        for node in nodes:
            fault = node.m_get_fault_state()
            if fault.m_get_total_failures() == 0:
                continue
            node_id = node.m_get_node_id()
            self._total_failures += fault.m_get_total_failures()
            self._faulted_nodes.append(fault.m_to_dict(node_id))
            if fault.m_is_tripped():
                self._bypassed_ids.append(node_id)
            if fault.m_get_consecutive_failures() > 0:
                self._failing_ids.append(node_id)
            if fault.m_get_last_error_ns() >= self._last_error_ns:
                self._last_error_ns = fault.m_get_last_error_ns()
                self._last_error = fault.m_get_last_error()

    def m_get_total_failures(self) -> int:
        """Return cumulative contained node failures across all nodes."""
        return self._total_failures

    def m_get_last_error(self) -> str:
        """Return the newest node error line (empty if none)."""
        return self._last_error

    def m_get_last_error_ns(self) -> int:
        """Return the monotonic timestamp of the newest node error (0 if none)."""
        return self._last_error_ns

    def get_bypassed_ids(self) -> tuple[str, ...]:
        """Return ids of nodes currently auto-bypassed by their circuit breaker."""
        return tuple(self._bypassed_ids)

    def get_failing_ids(self) -> tuple[str, ...]:
        """Return ids of nodes whose most recent block failed (run of failures still open)."""
        return tuple(self._failing_ids)

    def get_faulted_nodes(self) -> tuple[dict[str, object], ...]:
        """Return the serialized fault state of every node that ever failed."""
        return tuple(self._faulted_nodes)
