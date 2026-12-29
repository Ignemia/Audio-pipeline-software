"""What this computer is made of."""

from dataclasses import dataclass, field

from src.dsp_inference import InferenceDeviceInfo
from src.hardware.processor_facts import ProcessorFacts


@dataclass(frozen=True)
class HardwareFacts:
    """Read once per start and never changed; 0 MB of memory stands for "unknown"."""

    m_processor: ProcessorFacts = field(default_factory=ProcessorFacts)
    m_graphics: tuple[InferenceDeviceInfo, ...] | None = None  # None: nobody could look
    m_memory_mb: int = 0
