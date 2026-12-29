"""Finds which scanned class builds on or uses which other one."""

from tools.docs_extractor.class_record import ClassRecord
from tools.docs_extractor.enums import ClassEdgeKind


class ClassEdgeBuilder:
    """Turns base classes and imported names into relations between known classes."""

    def m_build(self, classes: list[ClassRecord]) -> list[tuple[str, str, ClassEdgeKind]]:
        """Return each relation once as (from, to, kind), in the order of the classes."""
        try:
            id_by_name = {record.m_name: record.m_class_id for record in classes}
            edges: dict[tuple[str, str, ClassEdgeKind], None] = {}
            for record in classes:
                for names, kind in (
                    (record.m_bases, ClassEdgeKind.INHERITS),
                    (record.m_imported_names, ClassEdgeKind.USES),
                ):
                    for name in names:
                        target_id = id_by_name.get(name)
                        if target_id is not None and target_id != record.m_class_id:
                            edges[(record.m_class_id, target_id, kind)] = None
            return list(edges)
        except Exception as exc:
            raise RuntimeError(f"Cannot relate the classes: {exc}") from exc
        finally:
            pass
