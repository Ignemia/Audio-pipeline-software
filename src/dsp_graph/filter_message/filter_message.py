"""Adds the name of a filter to a message, as the user reads it on its card."""


class FilterMessage:
    """Ids like 'comp' stay inside the app: a filter without a known name is not named."""

    @staticmethod
    def s_Name(message: str, filter_name: str) -> str:
        """Return the message with the filter's display name, or alone when there is none."""
        try:
            return f"{message}: '{filter_name}'" if filter_name else message
        except Exception:
            return message
        finally:
            pass
