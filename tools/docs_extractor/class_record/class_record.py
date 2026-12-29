"""What the deck knows about one class."""

from dataclasses import dataclass

from tools.docs_extractor.method_record import MethodRecord


@dataclass(frozen=True)
class ClassRecord:
    """A class with its place in the code, its bases and methods, and what its file imports."""

    # Names the class in addresses and files of the deck, so it must outlive other changes
    m_class_id: str
    m_name: str
    m_module: str
    m_file: str
    m_line: int
    m_doc: str
    m_bases: tuple[str, ...]
    m_methods: tuple[MethodRecord, ...]
    m_imported_names: tuple[str, ...]
