"""The closed value lists of the deck data; the page's TypeScript types name the same values."""

from enum import StrEnum


class CfgNodeKind(StrEnum):
    """What kind of step a flowchart box stands for."""

    ENTRY = "entry"
    STMT = "stmt"
    BRANCH = "branch"
    LOOP = "loop"
    TRY = "try"
    EXCEPT = "except"
    FINALLY = "finally"
    RETURN = "return"
    RAISE = "raise"
    EXIT = "exit"


class ClassEdgeKind(StrEnum):
    """How one class of the code is related to another."""

    INHERITS = "inherits"
    USES = "uses"


class MilestoneStatus(StrEnum):
    """How far a milestone of the roadmap is."""

    DONE = "done"
    IN_PROGRESS = "in_progress"
    PENDING = "pending"


class PlanStatus(StrEnum):
    """Where a plan document stands."""

    PLAN = "plan"
    PLAN_REVIEW = "plan_review"
    APPROVED = "approved"
    IMPLEMENTING = "implementing"
    DONE = "done"


class PlanStereotype(StrEnum):
    """What kind of type a planned class is."""

    CLASS = "class"
    ENUM = "enum"
    INTERFACE = "interface"
    CONSTANTS = "constants"


class PlanChange(StrEnum):
    """What a plan does to a class."""

    NEW = "new"
    EDIT = "edit"
    EXISTING = "existing"


class PlanRelationKind(StrEnum):
    """How two planned classes are related."""

    INHERITS = "inherits"
    IMPLEMENTS = "implements"
    COMPOSES = "composes"
    USES = "uses"


class PlanTestStatus(StrEnum):
    """Whether a planned test exists."""

    WRITTEN = "written"
    PENDING = "pending"
