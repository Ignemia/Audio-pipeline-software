"""What the deck knows about one method."""

from dataclasses import dataclass


@dataclass(frozen=True)
class MethodRecord:
    """Name, heading and flowchart of a method; an inner function is named outer.inner."""

    m_name: str
    m_signature: str
    m_doc: str
    m_graph: dict[str, object]
