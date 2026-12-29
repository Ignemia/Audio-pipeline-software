"""The page works out by itself which nodes are heard; it must find the ones the graph runs."""

import json
from typing import cast

from src.dsp_core import AudioNode
from src.dsp_graph.execution_plan_compiler import ExecutionPlanCompiler
from src.dsp_graph.graph_edge import GraphEdge
from tests.support.webapp_module_runner import WebappModuleRunner

NODE_IDS = ("input", "anc_input", "anc_filter", "gate", "eq", "output")
WIRINGS: tuple[tuple[tuple[str, str], ...], ...] = (
    (("input", "gate"), ("gate", "eq"), ("eq", "output")),
    (("input", "eq"), ("eq", "gate"), ("gate", "output")),
    (("input", "anc_filter"), ("anc_input", "anc_filter"), ("anc_filter", "output")),
    (("input", "gate"), ("gate", "output"), ("gate", "eq")),
    (("input", "gate"), ("input", "eq"), ("gate", "output"), ("eq", "output")),
    (("input", "gate"), ("eq", "output")),
    (),
)
PAGE_SCRIPT = """
const { signalOrder, wiredChain } = await import('./src/workstation/graphOrder.ts');
const ids = __IDS__;
process.stdout.write(JSON.stringify(__WIRINGS__.map((pairs) => {
  const wires = pairs.map(([fromNode, toNode]) => ({ fromNode, toNode }));
  return [signalOrder(ids, wires), wiredChain(ids, wires, 'input', 'output')];
})));
"""


class TestWebappGraphOrderParity:
    """With another rule the headphones would show other nodes than one hears."""

    def test_the_page_finds_the_nodes_the_graph_runs(self) -> None:
        """Alphabetical ids make the page break ties as the graph does."""
        try:
            ids = sorted(NODE_IDS)
            script = PAGE_SCRIPT.replace("__IDS__", json.dumps(ids))
            answers = WebappModuleRunner.s_Evaluate(
                script.replace("__WIRINGS__", json.dumps(WIRINGS))
            )
            nodes = dict.fromkeys(ids, cast(AudioNode, None))
            for wiring, (order, wired) in zip(WIRINGS, answers, strict=True):
                edges = [GraphEdge(source, target) for source, target in wiring]
                active, _ = ExecutionPlanCompiler.s_FindActiveNodes(nodes, edges)
                expected = ExecutionPlanCompiler.s_Sort(nodes, edges)
                assert expected == order, wiring
                assert [node_id for node_id in order if node_id in active] == wired, wiring
        except Exception:
            raise
        finally:
            pass
