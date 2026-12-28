"""One drained real-time event."""

from typing import NamedTuple


class DspEvent(NamedTuple):
    """The five values of an event, in the order the ring stores them."""

    m_code: int
    m_slot: int
    m_first_value: float
    m_second_value: float
    m_timestamp_ns: int
