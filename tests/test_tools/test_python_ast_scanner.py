"""PythonAstScanner: what the deck gets to know about each method."""

from pathlib import Path

from tools.docs_extractor import PythonAstScanner


class TestPythonAstScanner:
    """A method is packed with its name, signature and the first docstring line."""

    def test_a_method_carries_the_first_line_of_its_docstring(self, tmp_path: Path) -> None:
        """The second docstring line stays out; a method without one gets an empty text."""
        try:
            (tmp_path / "src").mkdir()
            source = (
                "class Meter:\n"
                "    def m_read(self) -> float:\n"
                '        """Return the level.\n\n        In dBFS."""\n'
                "        return 0.0\n\n"
                "    def m_clear(self) -> bool:\n"
                "        return True\n"
            )
            (tmp_path / "src" / "meter.py").write_text(source, encoding="utf-8")
            bundle = PythonAstScanner(tmp_path).m_scan()["uml_bundle"]
            assert isinstance(bundle, dict)
            strings = bundle["strings"]
            methods = bundle["classes"][0][7]
            packed = [[strings[index] for index in method] for method in methods]
            assert packed == [
                ["m_read", "(self) -> float", "Return the level."],
                ["m_clear", "(self) -> bool", ""],
            ]
        except Exception:
            raise
        finally:
            pass

    def test_a_plain_import_of_a_node_counts_for_that_node(self, tmp_path: Path) -> None:
        """'import src.dsp_nodes.eq' is an input of the eq module, not of all nodes."""
        try:
            (tmp_path / "src").mkdir()
            source = "import src.dsp_nodes.eq\n\n\nclass Meter:\n    pass\n"
            (tmp_path / "src" / "meter.py").write_text(source, encoding="utf-8")
            bundle = PythonAstScanner(tmp_path).m_scan()["modules_bundle"]
            assert isinstance(bundle, dict)
            assert bundle["modules"][0]["inputs"] == ["src.dsp_nodes.eq"]
        except Exception:
            raise
        finally:
            pass

    def test_a_signature_holds_types_defaults_and_all_arguments(self, tmp_path: Path) -> None:
        """A changed default is drift; the @overload lines are not methods of their own."""
        try:
            (tmp_path / "src").mkdir()
            source = (
                "from typing import overload\n\n\n"
                "class Meter:\n"
                "    @overload\n"
                "    def m_read(self, level: int) -> int: ...\n\n"
                "    def m_read(self, level: int = 0, *, peak: bool = False, **rest) -> int:\n"
                "        return level\n"
            )
            (tmp_path / "src" / "meter.py").write_text(source, encoding="utf-8")
            bundle = PythonAstScanner(tmp_path).m_scan()["uml_bundle"]
            assert isinstance(bundle, dict)
            strings = bundle["strings"]
            signatures = [strings[method[1]] for method in bundle["classes"][0][7]]
            assert signatures == ["(self, level: int=0, *, peak: bool=False, **rest) -> int"]
        except Exception:
            raise
        finally:
            pass
