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
                for path in sorted((repo / rel).rglob("*.py")):
                    tree = ast.parse(path.read_text(encoding="utf-8"))
                    for node in ast.walk(tree):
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
