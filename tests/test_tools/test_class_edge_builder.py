"""ClassEdgeBuilder: which relations between classes the deck draws."""

from tools.docs_extractor import ClassEdgeBuilder, ClassRecord
from tools.docs_extractor.enums import ClassEdgeKind


class TestClassEdgeBuilder:
    """Bases and imports of known classes become relations, each one once."""

    @staticmethod
    def c_Record(
        name: str, bases: tuple[str, ...] = (), imports: tuple[str, ...] = ()
    ) -> ClassRecord:
        """Return a class without methods."""
        try:
            return ClassRecord(name, name, "src.x", "src/x.py", 1, "", bases, (), imports)
        except Exception:
            raise
        finally:
            pass

    def test_a_base_is_inherited_and_an_import_is_used(self) -> None:
        """Unknown names, the class itself and repeated imports add nothing."""
        try:
            records = [
                self.c_Record("Meter"),
                self.c_Record("Peak", ("Meter", "ABC"), ("Meter", "Meter", "ABC", "Peak")),
            ]
            assert ClassEdgeBuilder().m_build(records) == [
                ("Peak", "Meter", ClassEdgeKind.INHERITS),
                ("Peak", "Meter", ClassEdgeKind.USES),
            ]
        except Exception:
            raise
        finally:
            pass
