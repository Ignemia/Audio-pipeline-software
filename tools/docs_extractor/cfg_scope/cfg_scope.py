"""Record of one open loop, handled try body or try with a finally part."""

from dataclasses import dataclass, field

from tools.docs_extractor.cfg_scope.enums import CfgJumpKind, CfgScopeKind


@dataclass
class CfgScope:
    """What is open around the current statement, and the jumps that wait at its border."""

    m_kind: CfgScopeKind
    # The box of the loop, for LOOP
    m_loop_node: int = -1
    # Whether no error gets past the handlers, for HANDLERS
    m_catches_all: bool = False
    # Open ends (box, label) of the jumps that stopped here, with the kind of each jump
    m_waiting: list[tuple[CfgJumpKind, list[tuple[int, str]]]] = field(default_factory=list)
