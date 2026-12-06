"""Fails the build when a library imports something its dependency rule forbids."""

from pathlib import Path

from tests.architecture.dependency_rules import DependencyRules
from tests.architecture.import_graph_scanner import ImportEdge, ImportGraphScanner

REPO = Path(__file__).resolve().parents[2]


class TestArchitectureDependencies:
    """Library-level and node-sibling import rules."""

    @classmethod
    def _all_edges(cls) -> list:
        edges: list = []
        for importer, rel in DependencyRules.LIBRARY_DIRS.items():
            edges.extend(ImportGraphScanner.scan(REPO, importer, rel))
        return edges

    def test_all_edges_allowed(self) -> None:
        offenders = []
        for edge in self._all_edges():
            target = ImportGraphScanner.library_of(edge.module)
            if target == edge.importer:
                continue
            # src.dsp is a prefix of src.dsp_core etc. only as text; library_of splits on dots so
            # this is exact
            if target not in DependencyRules.ALLOWED[edge.importer]:
                offenders.append(f"{edge.file} imports {edge.module}")
        assert offenders == []

    def test_core_has_no_dependencies(self) -> None:
        edges = ImportGraphScanner.scan(
            REPO, DependencyRules.CORE, DependencyRules.LIBRARY_DIRS[DependencyRules.CORE]
        )
        external = [
            e.file + " -> " + e.module
            for e in edges
            if ImportGraphScanner.library_of(e.module) != DependencyRules.CORE
        ]
        assert external == []

    def test_no_node_to_node_imports(self) -> None:
        offenders = []
        node_root = REPO / "src" / "dsp_nodes"
        for edge in self._all_edges():
            if edge.importer != DependencyRules.NODES or not edge.module.startswith(
                DependencyRules.NODES + "."
            ):
                continue
            rel = Path(edge.file).relative_to(Path("src") / "dsp_nodes")
            if len(rel.parts) < 2 or rel.parts[0] in DependencyRules.TOP_LEVEL_NODE_COMPOSITION:
                # top-level composition modules (catalog, factory) may import every node package
                continue
            own = rel.parts[0]
            sibling = edge.module.split(".")[2]
            if sibling != own and sibling not in DependencyRules.SHARED_NODE_PACKAGES.get(own, ()):
                offenders.append(f"{edge.file} imports {edge.module}")
        assert offenders == []
        assert node_root.is_dir()

    def test_scanner_reports_offenders_and_skips_main_guard(self, tmp_path: Path) -> None:
        lib = tmp_path / "src" / "dsp_core"
        lib.mkdir(parents=True)
        (lib / "bad.py").write_text(
            "import src.dsp_nodes\n\nif __name__ == '__main__':\n    import src.dsp_cli\n",
            encoding="utf-8",
        )
        edges = ImportGraphScanner.scan(tmp_path, "src.dsp_core", "src/dsp_core")
        assert [e.module for e in edges] == ["src.dsp_nodes"]
        assert isinstance(edges[0], ImportEdge)
