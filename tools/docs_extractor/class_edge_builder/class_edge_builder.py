"""Finds which scanned class builds on or uses which other one."""

from tools.docs_extractor.class_record import ClassRecord
from tools.docs_extractor.enums import ClassEdgeKind


class ClassEdgeBuilder:
    """Turns base classes and imported names into relations between known classes."""

    def m_build(self, classes: list[ClassRecord]) -> list[tuple[str, str, ClassEdgeKind]]:
        """Return each relation once as (from, to, kind), in the order of the classes."""
        try:
            owners: dict[str, list[str]] = {}
            for record in classes:
                for name in record.m_exported_names:
                    owners.setdefault(name, []).append(record.m_class_id)
            # a function name that several files use says nothing about where it comes from
            id_by_name = {name: ids[0] for name, ids in owners.items() if len(ids) == 1}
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
