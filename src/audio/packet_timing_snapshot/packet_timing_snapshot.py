"""Timing of the speaker packets, handed from the capture thread to the audio worker."""

from dataclasses import dataclass


@dataclass(frozen=True)
class PacketTimingSnapshot:
    """Running totals after the newest captured packet, replaced in one assignment."""

    m_sequence: int = 0  # number of the newest packet
    m_frames: int = 0  # frames of all packets so far
    m_timestamp_s: float = 0.0  # time of the newest packet on the local clock
    m_break_count: int = 0  # discontinuities so far
