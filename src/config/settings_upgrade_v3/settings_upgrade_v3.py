"""Upgrades settings of schema 3 to 4."""

from typing import ClassVar

from src.config.i_settings_upgrade_step import ISettingsUpgradeStep
from src.config.settings_json_keys import SettingsJsonKeys
from src.config.settings_upgrade_helper import SettingsUpgradeHelper
from src.dsp_core import NodeIds


class SettingsUpgradeV3(ISettingsUpgradeStep):
    """Compressor and limiter join the untouched test chain and get new defaults."""

    OLD_TEST_ENV_NODES: ClassVar[tuple[str, ...]] = ("input", "aec", "gate", "output")
    NEW_TEST_ENV_NODES: ClassVar[tuple[str, ...]] = (
        "input",
        "aec",
        "gate",
        "comp",
        "limiter",
        "output",
    )
    OLD_COMP_PARAMS: ClassVar[dict[str, object]] = {
        "thresh": -20.0,
        "ratio": 3.5,
        "knee": 6.0,
        "attack": 12.0,
        "release": 100.0,
        "lookahead": 1.5,
        "makeup": 4.0,
        "whisperBoost": 6.0,
        "yellTame": 50.0,
        "targetVol": 0.0,
    }
    OLD_LIMITER_PARAMS: ClassVar[dict[str, object]] = {
        "ceiling": -1.0,
        "release": 40.0,
        "lookahead": 1.5,
        "reactionMode": "fast",
        "truePeak": True,
    }
    # Written down here: a later change of the defaults must not change what this step does.
    NEW_COMP_PARAMS: ClassVar[dict[str, object]] = {
        "thresh": -20.0,
        "ratio": 3.5,
        "knee": 6.0,
        "attack": 12.0,
        "release": 100.0,
        "lookahead": 0.0,
        "makeup": 2.5,
        "whisperBoost": 4.5,
        "yellTame": 45.0,
        "targetVol": 0.0,
        "detectMode": "RMS",
        "rmsWindowMs": 10.0,
        "sidechainHpfHz": 100.0,
        "autoRelease": True,
    }
    NEW_LIMITER_PARAMS: ClassVar[dict[str, object]] = {
        "ceiling": -1.0,
        "release": 35.0,
        "lookahead": 1.5,
        "holdMs": 0.5,
        "reactionMode": "fast",
        "truePeak": True,
        "autoRelease": True,
    }

    @staticmethod
    def s_Upgrade(document: dict[str, object]) -> bool:
        """Chain comp/limiter into the untouched V3 test-env graph and refresh factory params."""
        try:
            SettingsUpgradeHelper.s_ReplaceUntouchedChain(
                document.get(SettingsJsonKeys.GRAPH),
                SettingsUpgradeV3.OLD_TEST_ENV_NODES,
                SettingsUpgradeV3.NEW_TEST_ENV_NODES,
            )

            raw_nodes = document.get(SettingsJsonKeys.NODES)
            return not isinstance(raw_nodes, dict) or (
                SettingsUpgradeHelper.s_RefreshNodeParams(
                    raw_nodes,
                    NodeIds.COMP,
                    SettingsUpgradeV3.OLD_COMP_PARAMS,
                    SettingsUpgradeV3.NEW_COMP_PARAMS,
                )
                and SettingsUpgradeHelper.s_RefreshNodeParams(
                    raw_nodes,
                    NodeIds.LIMITER,
                    SettingsUpgradeV3.OLD_LIMITER_PARAMS,
                    SettingsUpgradeV3.NEW_LIMITER_PARAMS,
                )
            )
        except Exception:
            return False
        finally:
            pass
