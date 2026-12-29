"""What is known about the processor."""

from dataclasses import dataclass


@dataclass(frozen=True)
class ProcessorFacts:
    """An empty name and a 0 stand for "unknown"."""

    m_name: str = ""
    m_cores: int = 0
    m_fast_cores: int = 0
    m_threads: int = 0
