"""The webapp's node ids, config modes and live states must equal the backend's."""

import re
from pathlib import Path

from src.dsp_core import NodeConfigMode, NodeIds, VoiceActivityState
from src.dsp_nodes.gate.enums import GateState
from src.dsp_nodes.speech_gate.enums import VadBackendId

SOURCE = Path(__file__).resolve().parents[2] / "frontend" / "webapp" / "src"


class TestWebappEnumMirrors:
    """Static comparison of the TypeScript unions and lists with the Python definitions."""

    def test_unions_and_node_list_match_the_backend(self) -> None:
        """A node, mode, speech state or detector the page does not know fails here."""
        try:
            types = (SOURCE / "types" / "pipeline.ts").read_text(encoding="utf-8")
            node_ids = {
                value
                for name, value in vars(NodeIds).items()
                if name.isupper() and isinstance(value, str)
            }
            for name, expected in (
                ("NodeId", node_ids),
                ("ConfigMode", {mode.value for mode in NodeConfigMode}),
                ("VoiceActivityState", {state.value for state in VoiceActivityState}),
                ("VadBackendId", {backend.value for backend in VadBackendId}),
                ("GateState", {state.value for state in GateState}),
            ):
                union = re.search(rf"type {name} =([^;]+);", types)
                assert union is not None, name
                assert set(re.findall(r"'(\w+)'", union.group(1))) == expected, name

            defaults = (SOURCE / "constants" / "pipelineDefaults.ts").read_text(encoding="utf-8")
            listed = re.search(r"ALL_CANVAS_NODES[^=]*= \[(.*?)\]", defaults, re.S)
            assert listed is not None
            assert set(re.findall(r"'(\w+)'", listed.group(1))) == node_ids
        except Exception:
            raise
        finally:
            pass
