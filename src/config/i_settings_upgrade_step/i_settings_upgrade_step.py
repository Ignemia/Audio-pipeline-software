"""One upgrade step of the saved settings."""

from abc import ABC, abstractmethod


class ISettingsUpgradeStep(ABC):
    """Leads from one schema version to the next; a released step is never changed again."""

    @staticmethod
    @abstractmethod
    def s_Upgrade(document: dict[str, object]) -> bool:
        """Change the document in place; False or an exception refuses the whole upgrade."""
        ...
