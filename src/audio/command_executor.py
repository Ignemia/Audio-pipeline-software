"""Contract for running node-mutating control commands on the thread that owns DSP state.

Grounded in docs/dsp_research/limiter_node_validation.md (live parameter change thread model):
control threads never mutate live DSP objects while the DSP worker is processing; they hand the
mutation to the worker, which applies it between audio blocks (Bencina, "Real-time audio
programming 101": communicate commands to the real-time context through queues, never shared
locks).
"""

from abc import ABC, abstractmethod
from collections.abc import Callable
from typing import TypeVar

from src.dsp_core import ServiceResult

T = TypeVar("T")


class INodeCommandExecutor(ABC):
    """Runs a control command so live DSP state is only ever mutated by its owning thread."""

    @abstractmethod
    def execute(
        self,
        command: Callable[[], ServiceResult[T]],
        timeout_s: float | None = None,
    ) -> ServiceResult[T]:
        """Run command and return its own result, or an error result on timeout or exception."""
