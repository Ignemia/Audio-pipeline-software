"""Starts and stops the worker threads of nodes and reports the ones that refuse."""

from collections.abc import Iterable

from src.dsp_core import AudioNode, DspLog, IAsyncWorkerNode
from src.dsp_graph.graph_constants import GraphConstants


class NodeWorkerSupervisor:
    """One way to start and stop workers, for graph nodes and solo clones alike.

    A node whose worker does not start does that work on the audio thread, so every
    failure leaves a log line with the node and the reason. Never called on the DSP thread.
    """

    @staticmethod
    def s_StartAll(nodes: Iterable[AudioNode]) -> int:
        """Start the worker of every node that has one; returns how many run."""
        try:
            started = 0
            for node in nodes:
                if not isinstance(node, IAsyncWorkerNode):
                    continue
                result = node.m_start_async_worker()
                if result.m_is_ok():
                    started += 1
                    continue
                DspLog.s_Warning(
                    GraphConstants.MSG_WORKER_NOT_STARTED,
                    node.m_get_node_id(),
                    reason=result.m_get_message(),
                )
            return started
        except Exception as exc:
            raise RuntimeError(f"Starting the node workers failed: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_StopAll(nodes: Iterable[AudioNode]) -> int:
        """Join every running worker; returns how many were stopped."""
        try:
            stopped = 0
            for node in nodes:
                if not isinstance(node, IAsyncWorkerNode) or not node.m_is_async_worker_running():
                    continue
                result = node.m_stop_async_worker()
                if result.m_is_ok():
                    stopped += 1
                    continue
                DspLog.s_Warning(
                    GraphConstants.MSG_WORKER_NOT_STOPPED,
                    node.m_get_node_id(),
                    reason=result.m_get_message(),
                )
            return stopped
        except Exception as exc:
            raise RuntimeError(f"Stopping the node workers failed: {exc}") from exc
        finally:
            pass
