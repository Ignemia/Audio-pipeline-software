"""What can surround a statement, and how a statement can leave its place."""

from enum import StrEnum


class CfgScopeKind(StrEnum):
    """The parts of a function that stop or redirect a jump out of them."""

    LOOP = "loop"
    HANDLERS = "handlers"
    FINALLY = "finally"


class CfgJumpKind(StrEnum):
    """A statement that does not go on to the next one."""

    RETURN = "return"
    RAISE = "raise"
    BREAK = "break"
    CONTINUE = "continue"
