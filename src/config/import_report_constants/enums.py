"""What a settings import did with a field."""

from enum import Enum


class ImportAction(Enum):
    """Disposition recorded for every field a tolerant settings import examined."""

    APPLIED = "applied"
    CLAMPED = "clamped"
    REJECTED = "rejected"
    SKIPPED = "skipped"

    def m_get_label(self) -> str:
        """Return the human-readable group heading rendered for this action."""
        try:
            labels = {
                "applied": "Applied",
                "clamped": "Clamped",
                "rejected": "Rejected",
                "skipped": "Skipped",
            }
            return labels.get(self.value, "Skipped")
        except Exception:
            return "Skipped"
        finally:
            pass

    def m_get_ui_class(self) -> str:
        """Return the CSS modifier class the UI applies to this action's rows."""
        try:
            classes = {
                "applied": "import-applied",
                "clamped": "import-clamped",
                "rejected": "import-rejected",
                "skipped": "import-skipped",
            }
            return classes.get(self.value, "import-skipped")
        except Exception:
            return "import-skipped"
        finally:
            pass
