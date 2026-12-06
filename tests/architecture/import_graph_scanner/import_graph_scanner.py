"""AST import scanner producing library-level dependency edges."""

import ast
from pathlib import Path

from tests.architecture.import_edge import ImportEdge


class ImportGraphScanner:
    """Finds imports, skipping those inside an `if __name__ == "__main__":` block."""

    MAIN_NAME: str = "__main__"
    DUNDER_NAME: str = "__name__"
    SRC_PREFIX: str = "src."

    @staticmethod
    def c_IsMainGuard(node: ast.AST) -> bool:
        """Return True if node is an `if __name__ == "__main__":` guard."""
        try:
            if not isinstance(node, ast.If) or not isinstance(node.test, ast.Compare):
                return False
            left = node.test.left
            comps = node.test.comparators
            return (
                isinstance(left, ast.Name)
                and left.id == ImportGraphScanner.DUNDER_NAME
                and len(comps) == 1
                and isinstance(comps[0], ast.Constant)
                and comps[0].value == ImportGraphScanner.MAIN_NAME
            )
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def c_Walk(node: ast.AST, out: list[str]) -> list[str]:
        """Recursively collect imported module names excluding __main__ guards."""
        try:
            for child in ast.iter_child_nodes(node):
                if ImportGraphScanner.c_IsMainGuard(child):
                    continue
                if isinstance(child, ast.ImportFrom) and child.level == 0 and child.module:
                    out.append(child.module)
                elif isinstance(child, ast.Import):
                    out.extend(alias.name for alias in child.names)
                ImportGraphScanner.c_Walk(child, out)
            return out
        except Exception:
            return out
        finally:
            pass

    @staticmethod
    def s_Scan(repo: Path, importer: str, rel_dir: str) -> list[ImportEdge]:
        """Return ImportEdge objects for every src.* import under rel_dir."""
        try:
            edges: list[ImportEdge] = []
            for path in sorted((repo / rel_dir).rglob("*.py")):
                tree = ast.parse(path.read_text(encoding="utf-8"))
                for module in ImportGraphScanner.c_Walk(tree, []):
                    if module.startswith(ImportGraphScanner.SRC_PREFIX):
                        edges.append(
                            ImportEdge(str(path.relative_to(repo)), importer, module)
                        )
            return edges
        except Exception:
            return []
        finally:
            pass

    @staticmethod
    def s_LibraryOf(module: str) -> str:
        """Return the top two dotted segments, e.g. src.dsp_math."""
        try:
            return ".".join(module.split(".")[:2])
        except Exception:
            return module
        finally:
            pass
