"""One drained real-time event."""

from typing import NamedTuple


class DspEvent(NamedTuple):
    """The five values of an event, in the order the ring stores them."""

    m_code: int
    m_slot: int
    m_arg_a: float
    m_arg_b: float
    m_timestamp_ns: int
