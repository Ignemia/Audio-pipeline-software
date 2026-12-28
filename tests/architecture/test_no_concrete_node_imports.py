"""Architectural import guard: host packages never import concrete DSP node classes."""

import ast
from pathlib import Path

from tests.support.capability_test_constants import CapabilityTestConstants


class TestNoConcreteNodeImports:
    """Host packages depend on capabilities, never on concrete node classes."""

    def test_host_packages_import_no_node_classes(self) -> None:
        """Verify host layers depend on capabilities rather than *Node concrete classes."""
        try:
            repo = Path(__file__).resolve().parents[2]
            offenders: list[str] = []
            for rel in CapabilityTestConstants.HOST_DIRS:
                entry = repo / rel
                sources = [entry] if entry.is_file() else sorted(entry.rglob("*.py"))
                assert sources, f"guarded path is gone or empty: {rel}"
                for path in sources:
                    tree = ast.parse(path.read_text(encoding="utf-8"))
                    for node in ast.walk(tree):
                        if isinstance(node, ast.Import):
                            for alias in node.names:
                                if alias.name.startswith(CapabilityTestConstants.NODE_PACKAGE):
                                    offenders.append(f"{path.relative_to(repo)}:{alias.name}")
                        if isinstance(node, ast.ImportFrom) and (
                            node.module or ""
                        ).startswith(CapabilityTestConstants.NODE_PACKAGE):
                            for alias in node.names:
                                if alias.name.endswith(
                                    CapabilityTestConstants.NODE_CLASS_SUFFIX
                                ):
                                    offenders.append(
                                        f"{path.relative_to(repo)}:{alias.name}"
                                    )
            assert offenders == []
        except Exception:
            raise
        finally:
            pass
