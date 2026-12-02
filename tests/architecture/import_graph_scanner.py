"""AST import scanner producing library-level dependency edges."""

import ast
from pathlib import Path


class ImportEdge:
    """One import from a file to another module."""

    def __init__(self, file: str, importer: str, module: str) -> None:
        self.file: str = file
        self.importer: str = importer
        self.module: str = module


class ImportGraphScanner:
    """Finds imports, skipping those inside an `if __name__ == "__main__":` block."""

    MAIN_NAME: str = "__main__"
    DUNDER_NAME: str = "__name__"
    SRC_PREFIX: str = "src."

    @classmethod
    def _is_main_guard(cls, node: ast.AST) -> bool:
        if not isinstance(node, ast.If) or not isinstance(node.test, ast.Compare):
            return False
        left = node.test.left
        comps = node.test.comparators
        return (
            isinstance(left, ast.Name)
            and left.id == cls.DUNDER_NAME
            and len(comps) == 1
            and isinstance(comps[0], ast.Constant)
            and comps[0].value == cls.MAIN_NAME
        )

    @classmethod
    def _walk(cls, node: ast.AST, out: list) -> list:
        for child in ast.iter_child_nodes(node):
            if cls._is_main_guard(child):
                continue
            if isinstance(child, ast.ImportFrom) and child.level == 0 and child.module:
                out.append(child.module)
            elif isinstance(child, ast.Import):
                out.extend(alias.name for alias in child.names)
            cls._walk(child, out)
        return out

    @classmethod
    def scan(cls, repo: Path, importer: str, rel_dir: str) -> list:
        """Return ImportEdge objects for every src.* import under rel_dir."""
        edges: list = []
        for path in sorted((repo / rel_dir).rglob("*.py")):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for module in cls._walk(tree, []):
                if module.startswith(cls.SRC_PREFIX):
                    edges.append(ImportEdge(str(path.relative_to(repo)), importer, module))
        return edges

    @classmethod
    def library_of(cls, module: str) -> str:
        """Return the top two dotted segments, e.g. src.dsp_math."""
        return ".".join(module.split(".")[:2])
