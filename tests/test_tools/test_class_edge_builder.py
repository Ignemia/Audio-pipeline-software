"""ClassEdgeBuilder: which relations between classes the deck draws."""

from tools.docs_extractor import ClassEdgeBuilder, ClassRecord
from tools.docs_extractor.enums import ClassEdgeKind


class TestClassEdgeBuilder:
    """Bases and imports of known classes become relations, each one once."""

    @staticmethod
    def c_Record(
        name: str,
        bases: tuple[str, ...] = (),
        imports: tuple[str, ...] = (),
        exports: tuple[str, ...] = (),
    ) -> ClassRecord:
        """Return a class without methods."""
        try:
            return ClassRecord(
                name, name, "src.x", "src/x.py", 1, "", bases, (), imports, exports or (name,)
            )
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

    def test_a_function_is_used_through_its_file(self) -> None:
        """An import of a function points at its file, unless several files have that name."""
        try:
            records = [
                self.c_Record("src.a", exports=("Math_Peak", "Run")),
                self.c_Record("src.b", exports=("Run",)),
                self.c_Record("Meter", imports=("Math_Peak", "Run")),
            ]
            assert ClassEdgeBuilder().m_build(records) == [("Meter", "src.a", ClassEdgeKind.USES)]
        except Exception:
            raise
        finally:
            pass
