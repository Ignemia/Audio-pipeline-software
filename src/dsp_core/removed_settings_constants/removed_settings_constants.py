"""Settings that no longer exist."""

from typing import ClassVar

from src.dsp_core.node_ids import NodeIds


class RemovedSettingsConstants:
    """Settings that no longer exist, by node; older settings files still hold them."""

    REMOVED_PARAMS: ClassVar[dict[str, frozenset[str]]] = {
        NodeIds.SPEECH_GATE: frozenset({"singingOpensGate", "modelPath"}),
        NodeIds.OUTPUT: frozenset({"dest"}),
    }
