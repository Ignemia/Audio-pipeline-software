"""What one processed speech gate block decided and did."""

from dataclasses import dataclass

from src.dsp_core import VoiceActivityState


@dataclass(frozen=True)
class SpeechGateBlockReading:
    """One block for the push-to-talk hook and the telemetry."""

    m_sample_count: int
    m_sample_rate: int
    m_is_enabled: bool
    m_is_faulted: bool
    m_is_speech: bool  # the detector's decision, also valid while warming up
    m_state: VoiceActivityState
    m_probability: float
    m_warmup_hops: int  # hops left before the decision is trusted
    m_backend: str
    m_gain_linear: float  # at the end of the block
    m_latency_samples: int
    m_release_hold_samples: int  # the hook release waits this long (0 without alignment)
