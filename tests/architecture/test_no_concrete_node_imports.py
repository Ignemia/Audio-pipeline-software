"""Architectural import guard: host packages never import concrete DSP node classes."""

import importlib
import inspect
import re
from pathlib import Path

from src.dsp_core import AudioNode
from tests.architecture.dependency_rules import DependencyRules
from tests.architecture.import_graph_scanner import ImportGraphScanner
from tests.architecture.layout_rules import LayoutRules

REPO = Path(__file__).resolve().parents[2]


class TestNoConcreteNodeImports:
    """Host packages depend on capabilities, never on concrete node classes."""

    @staticmethod
    def c_NodeNames() -> set[str]:
        """Return the node classes of the node packages and the modules that hold them."""
        names: set[str] = set()
        try:
            for package in LayoutRules.PUBLIC_NAMES:
                module = importlib.import_module(f"{DependencyRules.NODES}.{package}")
                for _, member in inspect.getmembers(module, inspect.isclass):
                    if issubclass(member, AudioNode) and member is not AudioNode:
                        names |= {member.__name__, member.__module__.rsplit(".", 1)[-1]}
            return names
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_FindOffenders(repo: Path, paths: tuple[str, ...], node_names: set[str]) -> list[str]:
        """Return every import of a node class, of its module or of a whole node package."""
        try:
            offenders: list[str] = []
            packages = {f"{DependencyRules.NODES}.{name}" for name in LayoutRules.PUBLIC_NAMES}
            packages.add(DependencyRules.NODES)
            for rel_path in paths:
                assert (repo / rel_path).exists(), f"guarded path is gone: {rel_path}"
                for edge in ImportGraphScanner.s_Scan(repo, rel_path, rel_path):
                    parts = edge.m_module.split(".")
                    is_node_code = edge.m_module.startswith(DependencyRules.NODES)
                    if is_node_code and (node_names & {*parts} or edge.m_module in packages):
                        offenders.append(f"{edge.m_file} imports {edge.m_module}")
            return offenders
        except Exception:
            raise
        finally:
            pass

    def test_host_packages_import_no_node_classes(self) -> None:
        """Verify host layers depend on capabilities rather than on concrete node classes."""
        try:
            node_names = self.c_NodeNames()
            assert {"CompressorNode", "compressor_node", "DenoiseNode"} <= node_names
            names = {*node_names, "*"}
            assert self.c_FindOffenders(REPO, DependencyRules.HOST_PATHS, names) == []
        except Exception:
            raise
        finally:
            pass

    def test_every_way_to_import_a_node_is_reported(self, tmp_path: Path) -> None:
        """By name, by module, as a whole package and through a star; constants are free."""
        try:
            (tmp_path / "src" / "api").mkdir(parents=True)
            (tmp_path / "src" / "api" / "host.py").write_text(
                "from src.dsp_nodes.compressor import CompressorNode\n"
                "from src.dsp_nodes.compressor import compressor_node\n"
                "from src.dsp_nodes.compressor import *\n"
                "import src.dsp_nodes.compressor.compressor_node\n"
                "from src.dsp_nodes import compressor\n"
                "from ..dsp_nodes.compressor import CompressorNode as Comp\n"
                "from src.dsp_nodes.compressor import CompressorConstants\n",
                encoding="utf-8",
            )
            found = self.c_FindOffenders(
                tmp_path, ("src/api",), {"CompressorNode", "compressor_node", "*"}
            )
            assert [re.sub(r".*imports ", "", one) for one in found] == [
                "src.dsp_nodes.compressor.CompressorNode",
                "src.dsp_nodes.compressor.compressor_node",
                "src.dsp_nodes.compressor.*",
                "src.dsp_nodes.compressor.compressor_node",
                "src.dsp_nodes.compressor",
                "src.dsp_nodes.compressor.CompressorNode",
            ]
        except Exception:
            raise
        finally:
            pass
