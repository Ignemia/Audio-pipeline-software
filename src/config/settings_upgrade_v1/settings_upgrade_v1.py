"""Upgrades settings of schema 1 to 2."""

from typing import ClassVar

from src.config.default_settings_factory import DefaultSettingsFactory
from src.config.i_settings_upgrade_step import ISettingsUpgradeStep
from src.config.node_position2_d import NodePosition2D
from src.config.settings_json_keys import SettingsJsonKeys
from src.config.settings_upgrade_helper import SettingsUpgradeHelper
from src.config.settings_upgrade_v2 import SettingsUpgradeV2


class SettingsUpgradeV1(ISettingsUpgradeStep):
    """The echo canceller joins the untouched default chain, and its cards move."""

    OLD_TEST_ENV_NODES: ClassVar[tuple[str, ...]] = ("input", "output")
    OLD_FULL_NODES: ClassVar[tuple[str, ...]] = (
        "input",
        "gate",
        "denoise",
        "hpf",
        "comp",
        "eq",
        "limiter",
        "output",
    )
    OLD_NODE_POSITIONS: ClassVar[dict[str, tuple[float, float]]] = {
        "node-input": (50.0, 70.0),
        "node-aec": (280.0, 210.0),
        "node-anc-input": (50.0, 240.0),
        "node-anc-filter": (280.0, 155.0),
        "node-gate": (280.0, 70.0),
        "node-denoise": (510.0, 70.0),
        "node-hpf": (740.0, 70.0),
        "node-comp": (50.0, 380.0),
        "node-eq": (280.0, 380.0),
        "node-limiter": (510.0, 380.0),
        "node-output": (740.0, 380.0),
    }

    @staticmethod
    def s_Upgrade(document: dict[str, object]) -> bool:
        """Upgrade untouched v1 default topologies and 5+4 grid coordinates to v2."""
        try:
            raw_graph = document.get(SettingsJsonKeys.GRAPH)
            if not SettingsUpgradeHelper.s_ReplaceUntouchedChain(
                raw_graph,
                SettingsUpgradeV1.OLD_TEST_ENV_NODES,
                SettingsUpgradeV2.OLD_TEST_ENV_NODES,
            ):
                SettingsUpgradeHelper.s_ReplaceUntouchedChain(
                    raw_graph,
                    SettingsUpgradeV1.OLD_FULL_NODES,
                    SettingsUpgradeV2.OLD_FULL_NODES,
                )

            raw_layout = document.get(SettingsJsonKeys.LAYOUT)
            if isinstance(raw_layout, dict):
                raw_positions = raw_layout.get(SettingsJsonKeys.NODE_POSITIONS)
                if isinstance(raw_positions, dict) and SettingsUpgradeV1.c_IsLayoutUntouched(
                    raw_positions, SettingsUpgradeV1.OLD_NODE_POSITIONS
                ):
                    raw_layout[SettingsJsonKeys.NODE_POSITIONS] = {
                        dom_id: NodePosition2D(*place).m_to_dict()
                        for dom_id, place in SettingsUpgradeV2.OLD_NODE_POSITIONS.items()
                    }
            return True
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def c_IsLayoutUntouched(
        raw_positions: dict[str, object],
        expected_positions: dict[str, tuple[float, float]],
    ) -> bool:
        """Return True if every stored coordinate matches untouched legacy v1 defaults."""
        try:
            if not raw_positions:
                return False
            for raw_key, pos_val in raw_positions.items():
                dom_key = DefaultSettingsFactory.s_ToDomNodeId(raw_key)
                expected = expected_positions.get(dom_key)
                if expected is None or not SettingsUpgradeHelper.s_IsCardAt(pos_val, expected):
                    return False
            return True
        except Exception as exc:
            raise RuntimeError("Failed to compare the card places") from exc
        finally:
            pass
