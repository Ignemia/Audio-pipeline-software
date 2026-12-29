"""Packs the class graph into a string table and rows of numbers."""

from tools.docs_extractor.class_edge_builder import ClassEdgeBuilder
from tools.docs_extractor.class_record import ClassRecord
from tools.docs_extractor.enums import ClassEdgeKind
from tools.docs_extractor.string_interner import StringInterner


class UmlBundlePacker:
    """Writes every text of the class graph once and refers to it by its position."""

    def m_pack(self, classes: list[ClassRecord]) -> dict[str, object]:
        """Return the string table, the packed classes and the relations between them."""
        try:
            strings = StringInterner()
            packed = [self.__m_pack_class(record, strings) for record in classes]
            for kind in ClassEdgeKind:
                strings.m_intern(kind)
            edges = [
                [strings.m_intern(text) for text in (source, target, kind)]
                for source, target, kind in ClassEdgeBuilder().m_build(classes)
            ]
            return {"strings": strings.m_values(), "classes": packed, "edges": edges}
        except Exception as exc:
            raise RuntimeError(f"Cannot pack the class graph: {exc}") from exc
        finally:
            pass

    def __m_pack_class(self, record: ClassRecord, strings: StringInterner) -> list[object]:
        """Return one class in the field order that the page (deckLoader.ts) reads by position.

        id, name, module, file, line, docstring, bases, methods; a method is
        [name, signature, doc]. Everything but the line is a position in the string table.
        """
        try:
            bases = [strings.m_intern(base) for base in record.m_bases]
            methods = [
                [strings.m_intern(text) for text in (item.m_name, item.m_signature, item.m_doc)]
                for item in record.m_methods
            ]
            return [
                strings.m_intern(record.m_class_id),
                strings.m_intern(record.m_name),
                strings.m_intern(record.m_module),
                strings.m_intern(record.m_file),
                record.m_line,
                strings.m_intern(record.m_doc),
                bases,
                methods,
            ]
        except Exception:
            raise
        finally:
            pass
