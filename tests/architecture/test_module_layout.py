"""Node package public-name snapshots (refactor stage S4.3)."""

import importlib
from pathlib import Path

from tests.architecture.layout_rules import LayoutRules

NODE_ROOT = Path(__file__).resolve().parents[2] / "src" / "dsp_nodes"


class TestModuleLayout:
    """Public names of the node packages."""

    def test_node_package_public_names_unchanged(self) -> None:
        """Every node package exports exactly the public names recorded in LayoutRules."""
        try:
            packages = {init.parent.name for init in NODE_ROOT.glob("*/__init__.py")}
            assert packages == set(LayoutRules.PUBLIC_NAMES)
            for package, names in LayoutRules.PUBLIC_NAMES.items():
                module = importlib.import_module(f"src.dsp_nodes.{package}")
                assert sorted(module.__all__) == sorted(names), package
                missing = [name for name in names if not hasattr(module, name)]
                assert missing == [], package
        except Exception:
            raise
        finally:
            pass
