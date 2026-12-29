"""Upgrades settings of schema 2 to 3."""

from typing import ClassVar

from src.config.canvas_layout_constants import CanvasLayoutConstants
from src.config.default_settings_factory import DefaultSettingsFactory
from src.config.i_settings_upgrade_step import ISettingsUpgradeStep
from src.config.node_position2_d import NodePosition2D
from src.config.settings_json_keys import SettingsJsonKeys
from src.config.settings_upgrade_helper import SettingsUpgradeHelper
from src.config.settings_upgrade_v3 import SettingsUpgradeV3
from src.dsp_core import NodeIds


class SettingsUpgradeV2(ISettingsUpgradeStep):
    """The untouched default chain is replaced by the new one, and the gate gets new defaults."""

    OLD_TEST_ENV_NODES: ClassVar[tuple[str, ...]] = ("input", "gate", "aec", "output")
    OLD_FULL_NODES: ClassVar[tuple[str, ...]] = (
        "input",
        "gate",
        "aec",
        "denoise",
        "hpf",
        "comp",
        "eq",
        "limiter",
        "output",
    )
    OLD_NODE_POSITIONS: ClassVar[dict[str, tuple[float, float]]] = {
        "node-input": (40.0, 70.0),
        "node-gate": (260.0, 70.0),
        "node-aec": (480.0, 70.0),
        "node-denoise": (700.0, 70.0),
        "node-hpf": (920.0, 70.0),
        "node-anc-input": (40.0, 225.0),
        "node-anc-filter": (260.0, 225.0),
        "node-comp": (40.0, 380.0),
        "node-eq": (260.0, 380.0),
        "node-limiter": (480.0, 380.0),
        "node-output": (700.0, 380.0),
    }
    OLD_GATE_PARAMS: ClassVar[dict[str, float]] = {
        "thresh": -42.0,
        "closeThresh": -48.0,
        "hold": 60.0,
        "release": 120.0,
        "floor": -80.0,
    }
    # Written down here: a later change of the defaults must not change what this step does.
    NEW_FULL_NODES: ClassVar[tuple[str, ...]] = (
        "input",
        "gate",
        "aec",
        "hpf",
        "speech_gate",
        "denoise",
        "eq",
        "limiter",
        "comp",
        "output",
    )
    NEW_GATE_PARAMS: ClassVar[dict[str, object]] = {
        "thresh": -48.0,
        "closeThresh": -54.0,
        "attack": 2.0,
        "hold": 150,
        "release": 200,
        "floor": -40,
        "detectMode": "RMS",
        "rmsWindowMs": 15.0,
        "sidechainEnabled": True,
        "sidechainHpfHz": 250.0,
        "sidechainLpfHz": 4500.0,
        "autoFloorMargin": True,
        "lookaheadMs": 20.0,
    }

    @staticmethod
    def s_Upgrade(document: dict[str, object]) -> bool:
        """Replace an untouched chain, its cards and the untouched gate values."""
        try:
            raw_graph = document.get(SettingsJsonKeys.GRAPH)
            if not SettingsUpgradeHelper.s_ReplaceUntouchedChain(
                raw_graph,
                SettingsUpgradeV2.OLD_TEST_ENV_NODES,
                SettingsUpgradeV3.OLD_TEST_ENV_NODES,
            ):
                SettingsUpgradeHelper.s_ReplaceUntouchedChain(
                    raw_graph,
                    SettingsUpgradeV2.OLD_FULL_NODES,
                    SettingsUpgradeV2.NEW_FULL_NODES,
                )

            raw_layout = document.get(SettingsJsonKeys.LAYOUT)
            if isinstance(raw_layout, dict):
                raw_positions = raw_layout.get(SettingsJsonKeys.NODE_POSITIONS)
                if isinstance(raw_positions, dict) and SettingsUpgradeV2.c_AreGateAndAecUntouched(
                    raw_positions, SettingsUpgradeV2.OLD_NODE_POSITIONS
                ):
                    for node_id, place in (
                        (NodeIds.AEC, CanvasLayoutConstants.LEGACY_AEC_PLACE),
                        (NodeIds.GATE, CanvasLayoutConstants.LEGACY_GATE_PLACE),
                    ):
                        dom_id = DefaultSettingsFactory.s_ToDomNodeId(node_id)
                        raw_positions[dom_id] = NodePosition2D(*place).m_to_dict()

            raw_nodes = document.get(SettingsJsonKeys.NODES)
            return not isinstance(raw_nodes, dict) or SettingsUpgradeHelper.s_RefreshNodeParams(
                raw_nodes,
                NodeIds.GATE,
                SettingsUpgradeV2.OLD_GATE_PARAMS,
                SettingsUpgradeV2.NEW_GATE_PARAMS,
            )
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def c_AreGateAndAecUntouched(
        raw_positions: dict[str, object],
        v2_positions: dict[str, tuple[float, float]],
    ) -> bool:
        """Return True when node-gate and node-aec still sit at untouched V2 coordinates."""
        try:
            dom_ids = (
                DefaultSettingsFactory.s_ToDomNodeId(NodeIds.GATE),
                DefaultSettingsFactory.s_ToDomNodeId(NodeIds.AEC),
            )
            return all(
                SettingsUpgradeHelper.s_IsCardAt(raw_positions.get(dom_id), v2_positions[dom_id])
                for dom_id in dom_ids
            )
        except Exception as exc:
            raise RuntimeError("Failed to compare the card places") from exc
        finally:
            pass
