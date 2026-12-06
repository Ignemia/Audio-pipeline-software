"""Capability: nodes that own a background worker thread started by the engine."""

from abc import ABC, abstractmethod

from src.dsp_core.service_result import ServiceResult


class IAsyncWorkerNode(ABC):
    """A node whose heavy work runs off the DSP thread between engine start and stop."""

    @abstractmethod
    def m_start_async_worker(self) -> ServiceResult[bool]:
        """Start the worker thread and switch the node to asynchronous execution."""
        ...

    @abstractmethod
    def m_stop_async_worker(self) -> ServiceResult[bool]:
        """Join the worker thread and return the node to synchronous execution."""
        ...

    @abstractmethod
    def m_is_async_worker_running(self) -> bool:
        """Return True while the worker thread is alive."""
        ...
