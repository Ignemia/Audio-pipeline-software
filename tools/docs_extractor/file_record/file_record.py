"""What the deck knows about one Python file."""

from dataclasses import dataclass

from tools.docs_extractor.class_record import ClassRecord


@dataclass(frozen=True)
class FileRecord:
    """The module a file belongs to, the modules it imports and the classes it holds."""

    m_module: str
    m_imported_modules: frozenset[str]
    m_classes: tuple[ClassRecord, ...]
