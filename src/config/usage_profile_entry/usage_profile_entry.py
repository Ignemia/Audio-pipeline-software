"""One choice of the first-start question: its words, its chain and the earbud question."""

from dataclasses import dataclass


@dataclass(frozen=True)
class UsageProfileEntry:
    """One choice of the first-start question: its words, its chain and the earbud question."""

    m_title: str
    m_text: str
    # The nodes between microphone and output, in order, with what differs from the defaults. A
    # node that uses one of its presets by name has that name here too, as ACTIVE_PRESET.
    m_overrides: dict[str, dict[str, object]]
    m_asks_for_earbuds: bool = False  # echo cancellation is left out with earbuds or headphones
    m_input_trim_db: float | None = None  # level of the microphone; None keeps the user's own
