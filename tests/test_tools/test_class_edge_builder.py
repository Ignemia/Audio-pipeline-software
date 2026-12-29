"""ClassEdgeBuilder: which relations between classes the deck draws."""

from tools.docs_extractor import ClassEdgeBuilder, ClassRecord
from tools.docs_extractor.enums import ClassEdgeKind


class TestClassEdgeBuilder:
    """Bases and imports of known classes become relations, each one once."""

    @staticmethod
    def c_Record(
        class_id: int, name: str, bases: tuple[str, ...] = (), imports: tuple[str, ...] = ()
    ) -> ClassRecord:
        """Return a class without methods."""
        try:
            return ClassRecord(class_id, name, "src.x", "src/x.py", 1, "", bases, (), imports)
        except Exception:
            raise
        finally:
            pass

    def test_a_base_is_inherited_and_an_import_is_used(self) -> None:
        """Unknown names, the class itself and repeated imports add nothing."""
        try:
            records = [
                self.c_Record(0, "Meter"),
                self.c_Record(1, "Peak", ("Meter", "ABC"), ("Meter", "Meter", "ABC", "Peak")),
            ]
            assert ClassEdgeBuilder().m_build(records) == [
                (1, 0, ClassEdgeKind.INHERITS),
                (1, 0, ClassEdgeKind.USES),
            ]
        except Exception:
            raise
        finally:
            pass
