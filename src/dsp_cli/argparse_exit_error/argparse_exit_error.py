"""Non-terminating argparse exit exception."""


class ArgparseExitError(Exception):
    """Raised instead of SystemExit so parsing never terminates the process."""

    def __init__(self, status: int, message: str) -> None:
        """Initialize exception with exit code and diagnostic message."""
        try:
            super().__init__(message)
            self.m_status: int = status
            self.m_message: str = message
        except Exception as exc:
            raise RuntimeError("Failed to initialize ArgparseExitError") from exc
        finally:
            pass

