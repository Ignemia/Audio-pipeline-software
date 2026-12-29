"""PythonAstScanner: what the deck gets to know about each method."""

import ast
from pathlib import Path

import pytest

from tools.docs_extractor import PythonAstScanner


class TestPythonAstScanner:
    """A method is recorded with its name, signature and the first docstring line."""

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
            methods = PythonAstScanner(tmp_path).m_scan()[0].m_classes[0].m_methods
            assert [(item.m_name, item.m_signature, item.m_doc) for item in methods] == [
                ("m_read", "(self) -> float", "Return the level."),
                ("m_clear", "(self) -> bool", ""),
            ]
        except Exception:
            raise
        finally:
            pass

    def test_an_unreadable_part_names_its_file(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A failure while reading imports is an error, not a class without arrows."""
        try:
            (tmp_path / "src").mkdir()
            (tmp_path / "src" / "meter.py").write_text("import src.gate\n", encoding="utf-8")

            def fail_to_walk(_tree: ast.AST) -> list[ast.AST]:
                """Stand in for ast.walk and fail."""
                try:
                    raise ValueError("odd node")
                except Exception:
                    raise
                finally:
                    pass

            monkeypatch.setattr(ast, "walk", fail_to_walk)
            with pytest.raises(RuntimeError, match=r"meter\.py: odd node"):
                PythonAstScanner(tmp_path).m_scan()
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
            files = PythonAstScanner(tmp_path).m_scan()
            assert files[0].m_imported_modules == {"src.dsp_nodes.eq"}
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
            methods = PythonAstScanner(tmp_path).m_scan()[0].m_classes[0].m_methods
            signatures = [item.m_signature for item in methods]
            assert signatures == ["(self, level: int=0, *, peak: bool=False, **rest) -> int"]
        except Exception:
            raise
        finally:
            pass
