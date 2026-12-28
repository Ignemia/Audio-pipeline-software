"""Immutable description of one bounded float parameter of a node."""

from dataclasses import dataclass


@dataclass(frozen=True)
class FloatParamSpec:
    """Allowed range, refusal message and storage field of one float parameter."""

    m_minimum: float
    m_maximum: float
    m_message: str
    m_field: str  # name of the attribute of the parameter store that holds the value
