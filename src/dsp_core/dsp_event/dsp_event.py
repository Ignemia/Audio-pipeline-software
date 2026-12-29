"""One drained real-time event."""

from typing import NamedTuple


class DspEvent(NamedTuple):
    """The values of an event, in the order the ring stores them."""

    m_code: int
    m_slot: int
    m_first_value: float
    m_second_value: float
    m_timestamp_ns: int
    m_payload: object | None = None  # the caught exception of a NODE_EXCEPTION
