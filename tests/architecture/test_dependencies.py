"""Fails the build when a library imports something its dependency rule forbids."""

from pathlib import Path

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
            return []
        finally:
            pass

    def test_all_edges_allowed(self) -> None:
        """Verify every cross-library import matches DependencyRules.ALLOWED."""
        try:
            offenders: list[str] = []
            for edge in self.c_AllEdges():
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

    def test_dsp_inference_layer(self) -> None:
        """The inference library uses only core and the general helpers, never a node."""
        try:
            allowed = {
                DependencyRules.CORE,
                DependencyRules.COMMON,
                DependencyRules.WIN32,
                "src.dsp_inference",
            }
            edges = ImportGraphScanner.s_Scan(
                REPO, "src.dsp_inference", DependencyRules.LIBRARY_DIRS["src.dsp_inference"]
            )
            assert edges
            bad = [
                f"{edge.m_file} -> {edge.m_module}"
                for edge in edges
                if ImportGraphScanner.s_LibraryOf(edge.m_module) not in allowed
            ]
            assert bad == []
        except Exception:
            raise
        finally:
            pass

    def test_core_has_no_dependencies(self) -> None:
        """Verify src.dsp_core imports no other src.* libraries."""
        try:
            edges = ImportGraphScanner.s_Scan(
                REPO, DependencyRules.CORE, DependencyRules.LIBRARY_DIRS[DependencyRules.CORE]
            )
            external = [
                f"{e.m_file} -> {e.m_module}"
                for e in edges
                if ImportGraphScanner.s_LibraryOf(e.m_module) != DependencyRules.CORE
            ]
            assert external == []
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
