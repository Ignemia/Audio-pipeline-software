"""Fails the build when a library imports something its dependency rule forbids."""

from pathlib import Path

import pytest

from tests.architecture.dependency_rules import DependencyRules
from tests.architecture.import_edge import ImportEdge
from tests.architecture.import_graph_scanner import ImportGraphScanner

REPO = Path(__file__).resolve().parents[2]


class TestArchitectureDependencies:
    """Library-level and node-sibling import rules."""

    @staticmethod
    def c_AllEdges() -> list[ImportEdge]:
        """Collect all src.* import edges across configured DSP libraries."""
        try:
            edges: list[ImportEdge] = []
            for importer, rel in DependencyRules.LIBRARY_DIRS.items():
                edges.extend(ImportGraphScanner.s_Scan(REPO, importer, rel))
            return edges
        except Exception:
            raise
        finally:
            pass

    def test_all_edges_allowed(self) -> None:
        """Verify every cross-library import matches DependencyRules.ALLOWED."""
        try:
            offenders: list[str] = []
            edges = self.c_AllEdges()
            # A library without an import was not looked at.
            assert {edge.m_importer for edge in edges} == set(DependencyRules.LIBRARY_DIRS)
            for edge in edges:
                target = ImportGraphScanner.s_LibraryOf(edge.m_module)
                if target == edge.m_importer:
                    continue
                if target not in DependencyRules.ALLOWED[edge.m_importer]:
                    offenders.append(f"{edge.m_file} imports {edge.m_module}")
            assert offenders == []
        except Exception:
            raise
        finally:
            pass

    def test_no_node_to_node_imports(self) -> None:
        """Verify DSP node subpackages never import sibling node subpackages."""
        try:
            offenders: list[str] = []
            node_root = REPO / "src" / "dsp_nodes"
            for edge in self.c_AllEdges():
                if edge.m_importer != DependencyRules.NODES or not edge.m_module.startswith(
                    DependencyRules.NODES + "."
                ):
                    continue
                rel = Path(edge.m_file).relative_to(Path("src") / "dsp_nodes")
                if (
                    len(rel.parts) < 2
                    or rel.parts[0] in DependencyRules.TOP_LEVEL_NODE_COMPOSITION
                ):
                    continue
                own = rel.parts[0]
                sibling = edge.m_module.split(".")[2]
                if (
                    sibling != own
                    and sibling not in DependencyRules.SHARED_NODE_PACKAGES.get(own, ())
                ):
                    offenders.append(f"{edge.m_file} imports {edge.m_module}")
            assert offenders == []
            assert node_root.is_dir()
        except Exception:
            raise
        finally:
            pass

    def test_every_folder_of_the_app_has_a_rule(self) -> None:
        """A new package under src is a library with allowed imports or a part of the host."""
        try:
            folders = {f"src/{init.parent.name}" for init in (REPO / "src").glob("*/*.py")}
            libraries = set(DependencyRules.LIBRARY_DIRS.values())
            hosts = {path for path in DependencyRules.HOST_PATHS if path.startswith("src/")}
            assert folders == libraries | hosts
            assert not libraries & hosts
            assert DependencyRules.LIBRARY_DIRS.keys() == DependencyRules.ALLOWED.keys()
        except Exception:
            raise
        finally:
            pass

    def test_a_scan_without_files_fails(self, tmp_path: Path) -> None:
        """A folder that is gone or empty, and a file that is no Python, are no clean result."""
        try:
            with pytest.raises(FileNotFoundError):
                ImportGraphScanner.s_Scan(tmp_path, "src.gone", "src/gone")
            (tmp_path / "broken.py").write_text("def (:\n", encoding="utf-8")
            with pytest.raises(SyntaxError):
                ImportGraphScanner.s_Scan(tmp_path, "broken", "broken.py")
        except Exception:
            raise
        finally:
            pass

    def test_the_app_imports_no_tools_and_no_tests(self) -> None:
        """Nothing under src needs a folder that is not part of the app."""
        try:
            offenders = [
                f"{edge.m_file} imports {edge.m_module}"
                for edge in ImportGraphScanner.s_Scan(REPO, "src", "src")
                if edge.m_module.split(".")[0] in DependencyRules.OUTSIDE_THE_APP
            ]
            assert offenders == []
        except Exception:
            raise
        finally:
            pass

    def test_scanner_reports_the_full_name_of_every_import(self, tmp_path: Path) -> None:
        """Packages imported from src, relative imports and our other folders are all seen."""
        try:
            own = tmp_path / "src" / "dsp_nodes" / "gate"
            own.mkdir(parents=True)
            (own / "bad.py").write_text(
                "import os\nimport numpy as np\nfrom src import dsp_cli\nfrom .. import eq\n"
                "from ..limiter import LimiterNode\nfrom .utils import Gate_Help\n"
                "import tools.bench\nfrom tests.support import Fake\nimport main\n",
                encoding="utf-8",
            )
            edges = ImportGraphScanner.s_Scan(tmp_path, "src.dsp_nodes", "src/dsp_nodes")
            assert [edge.m_module for edge in edges] == [
                "src.dsp_cli",
                "src.dsp_nodes.eq",
                "src.dsp_nodes.limiter.LimiterNode",
                "src.dsp_nodes.gate.utils.Gate_Help",
                "tools.bench",
                "tests.support.Fake",
                "main",
            ]
        except Exception:
            raise
        finally:
            pass

    def test_scanner_reports_offenders_and_skips_main_guard(self, tmp_path: Path) -> None:
        """Verify AST scanner reports top-level imports and ignores __main__ guards."""
        try:
            lib = tmp_path / "src" / "dsp_core"
            lib.mkdir(parents=True)
            (lib / "bad.py").write_text(
                "import src.dsp_nodes\n\nif __name__ == '__main__':\n    import src.dsp_cli\n",
                encoding="utf-8",
            )
            edges = ImportGraphScanner.s_Scan(tmp_path, "src.dsp_core", "src/dsp_core")
            assert [e.m_module for e in edges] == ["src.dsp_nodes"]
            assert isinstance(edges[0], ImportEdge)
        except Exception:
            raise
        finally:
            pass
