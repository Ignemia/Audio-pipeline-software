"""Standards configuration package."""

from tests.architecture.standards_validator.standards_config.enums import (
    StandardsRuleId,
    ViolationSeverity,
)
from tests.architecture.standards_validator.standards_config.standards_config import (
    StandardsConfig,
)

__all__ = ["StandardsConfig", "StandardsRuleId", "ViolationSeverity"]
