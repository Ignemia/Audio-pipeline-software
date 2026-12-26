"""What one reading found about one of the six networks."""

from dataclasses import dataclass


@dataclass(frozen=True)
class SoundNews:
    """The texts of its card."""

    m_points: str = ""  # of its best network, as a whole
    m_stage: str = ""  # the same in its stage
    m_work: str = ""  # what is done now
    m_tone: str = "MUTED"  # colour of that
    m_goal: str = ""
    m_count: tuple[int, int] | None = None  # networks tested of the generation, of how many
