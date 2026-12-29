"""AST import scanner producing library-level dependency edges."""

import ast
from pathlib import Path

from tests.architecture.import_edge import ImportEdge


class ImportGraphScanner:
    """Finds imports, skipping those inside an `if __name__ == "__main__":` block."""

    MAIN_NAME: str = "__main__"
    DUNDER_NAME: str = "__name__"
    # The packages of this repository; an import of anything else is a library's or Python's own.
    OWN_PACKAGES: frozenset[str] = frozenset({"src", "tools", "tests", "installer", "main"})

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
            raise
        finally:
            pass

    @staticmethod
    def c_Walk(node: ast.AST, out: list[str], package: str = "") -> list[str]:
        """Recursively collect imported names, `from X import Y` as X.Y, without __main__ guards."""
        try:
            for child in ast.iter_child_nodes(node):
                if ImportGraphScanner.c_IsMainGuard(child):
                    continue
                if isinstance(child, ast.ImportFrom):
                    source = ImportGraphScanner.c_Source(child, package)
                    out.extend(f"{source}.{alias.name}" for alias in child.names)
                elif isinstance(child, ast.Import):
                    out.extend(alias.name for alias in child.names)
                ImportGraphScanner.c_Walk(child, out, package)
            return out
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Source(node: ast.ImportFrom, package: str) -> str:
        """Return the full name of the module that is imported from; dots start at package."""
        try:
            if node.level == 0:
                return node.module or ""
            parts = package.split(".")
            base = parts[: len(parts) - node.level + 1]
            return ".".join([*base, node.module] if node.module else base)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Scan(repo: Path, importer: str, rel_dir: str) -> list[ImportEdge]:
        """Return ImportEdge objects for every import of our own code in this folder or file."""
        try:
            edges: list[ImportEdge] = []
            root = repo / rel_dir
            files = [root] if root.is_file() else sorted(root.rglob("*.py"))
            if not files:
                raise FileNotFoundError(f"{root} has no Python file to scan")
            for path in files:
                tree = ast.parse(path.read_text(encoding="utf-8"))
                package = ".".join(path.relative_to(repo).parent.parts)
                for module in ImportGraphScanner.c_Walk(tree, [], package):
                    if module.split(".")[0] in ImportGraphScanner.OWN_PACKAGES:
                        edges.append(
                            ImportEdge(str(path.relative_to(repo)), importer, module)
                        )
            return edges
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_LibraryOf(module: str) -> str:
        """Return the top two dotted segments, e.g. src.dsp_math."""
        try:
            return ".".join(module.split(".")[:2])
        except Exception:
            raise
        finally:
            pass
