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

    def test_a_new_class_does_not_move_the_others(self, tmp_path: Path) -> None:
        """A class is addressed by its name, so a second one of that name is an error."""
        try:
            (tmp_path / "src").mkdir()
            (tmp_path / "src" / "meter.py").write_text("class Meter:\n    pass\n", encoding="utf-8")
            (tmp_path / "src" / "amp.py").write_text("class Amp:\n    pass\n", encoding="utf-8")
            files = PythonAstScanner(tmp_path).m_scan()
            ids = [record.m_class_id for file in files for record in file.m_classes]
            assert ids == ["Amp", "Meter"]
            (tmp_path / "src" / "new.py").write_text("class METER:\n    pass\n", encoding="utf-8")
            with pytest.raises(RuntimeError, match="two classes are named METER"):
                PythonAstScanner(tmp_path).m_scan()
        except Exception:
            raise
        finally:
            pass

    def test_the_functions_of_a_file_are_recorded(self, tmp_path: Path) -> None:
        """Functions outside of classes form one entry with their flowcharts."""
        try:
            (tmp_path / "src" / "eq").mkdir(parents=True)
            source = (
                '"""Helpers."""\n\n\n'
                "def Eq_Gain(level: float) -> float:\n"
                "    return level\n\n\n"
                "class Meter:\n    pass\n"
            )
            (tmp_path / "src" / "eq" / "utils.py").write_text(source, encoding="utf-8")
            meter, functions = PythonAstScanner(tmp_path).m_scan()[0].m_classes
            assert (meter.m_class_id, meter.m_is_class) == ("Meter", True)
            assert (functions.m_class_id, functions.m_is_class) == ("src.eq.utils", False)
            assert (functions.m_name, functions.m_doc) == ("functions of eq.utils", "Helpers.")
            assert functions.m_methods[0].m_signature == "(level: float) -> float"
            nodes = functions.m_methods[0].m_graph["nodes"]
            assert isinstance(nodes, list) and nodes[1][2] == "return level"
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
