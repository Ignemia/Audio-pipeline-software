"""Point-in-time summary of node fault containment across registered graph nodes."""

from collections.abc import Iterable

from src.dsp_core import AudioNode, NodeFaultConstants


class PipelineFaultSummary:
    """Aggregates NodeFaultState of every graph node and active audition clone."""

    AUDITION_ID_SUFFIX: str = " (audition)"

    def __init__(
        self,
        nodes: Iterable[AudioNode],
        audition_nodes: Iterable[AudioNode] = (),
        chain_ids: Iterable[str] | None = None,
    ) -> None:
        """Scan graph nodes and audition clones for fault totals and tripped IDs.

        Only nodes that can degrade what the user hears (enabled, and in chain_ids when
        given; every enabled audition clone) are listed as bypassed or failing. Every
        faulted node stays in faulted_nodes with an "active" flag. Clone failures are not
        added to the total, which therefore never decreases.
        """
        try:
            self.__m_total_failures: int = 0
            self.__m_last_error: str = NodeFaultConstants.NO_ERROR_TEXT
            self.__m_last_error_ns: int = NodeFaultConstants.NEVER_NS
            self.__m_bypassed_ids: list[str] = []
            self.__m_failing_ids: list[str] = []
            self.__m_faulted_nodes: list[dict[str, object]] = []
            chain = None if chain_ids is None else frozenset(chain_ids)
            for node in nodes:
                node_id = node.m_get_node_id()
                in_chain = chain is None or node_id in chain
                self.__m_scan_node(node, node_id, node.m_enabled and in_chain, counted=True)
            for clone in audition_nodes:
                label = clone.m_get_node_id() + PipelineFaultSummary.AUDITION_ID_SUFFIX
                self.__m_scan_node(clone, label, clone.m_enabled, counted=False)
        except Exception as exc:
            raise RuntimeError("Failed to build PipelineFaultSummary") from exc
        finally:
            pass

    def __m_scan_node(self, node: AudioNode, node_id: str, active: bool, counted: bool) -> bool:
        """Fold one node's fault state into the summary under node_id."""
        try:
            fault = node.m_get_fault_state()
            if fault.m_get_total_failures() == 0:
                return False
            if counted:
                self.__m_total_failures += fault.m_get_total_failures()
            entry = fault.m_to_dict(node_id)
            entry[NodeFaultConstants.KEY_ACTIVE] = active
            self.__m_faulted_nodes.append(entry)
            if active and fault.m_is_tripped():
                self.__m_bypassed_ids.append(node_id)
            if active and fault.m_get_consecutive_failures() > 0:
                self.__m_failing_ids.append(node_id)
            if fault.m_get_last_error_ns() >= self.__m_last_error_ns:
                self.__m_last_error_ns = fault.m_get_last_error_ns()
                self.__m_last_error = fault.m_get_last_error()
            return True
        except Exception as exc:
            raise RuntimeError(f"Failed scanning fault state of {node_id}") from exc
        finally:
            pass

    def m_get_total_failures(self) -> int:
        """Return cumulative contained node failures across all nodes."""
        try:
            return self.__m_total_failures
        except Exception:
            return 0
        finally:
            pass

    def m_get_last_error(self) -> str:
        """Return the newest node error line (empty if none)."""
        try:
            return self.__m_last_error
        except Exception:
            return NodeFaultConstants.NO_ERROR_TEXT
        finally:
            pass

    def m_get_last_error_ns(self) -> int:
        """Return the monotonic timestamp of the newest node error (0 if none)."""
        try:
            return self.__m_last_error_ns
        except Exception:
            return NodeFaultConstants.NEVER_NS
        finally:
            pass

    def m_get_bypassed_ids(self) -> tuple[str, ...]:
        """Return ids of nodes currently auto-bypassed by their circuit breaker."""
        try:
            return tuple(self.__m_bypassed_ids)
        except Exception:
            return ()
        finally:
            pass

    def m_get_failing_ids(self) -> tuple[str, ...]:
        """Return ids of nodes whose most recent block failed."""
        try:
            return tuple(self.__m_failing_ids)
        except Exception:
            return ()
        finally:
            pass

    def m_get_faulted_nodes(self) -> tuple[dict[str, object], ...]:
        """Return serialized fault state of every node that ever failed."""
        try:
            return tuple(self.__m_faulted_nodes)
        except Exception:
            return ()
        finally:
            pass

