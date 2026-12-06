"""Immutable import dependency edge record."""


class ImportEdge:
    """One import from a file to another module."""

    def __init__(self, file: str, importer: str, module: str) -> None:
        """Store source relative path, importer package, and imported module string."""
        try:
            self.m_file: str = file
            self.m_importer: str = importer
            self.m_module: str = module
        except Exception:
            raise
        finally:
            pass
