"""Upgrades settings of schema 5 to 6."""

from src.config.enums import UsageProfile
from src.config.i_settings_upgrade_step import ISettingsUpgradeStep
from src.config.settings_json_keys import SettingsJsonKeys
from src.config.settings_upgrade_helper import SettingsUpgradeHelper
from src.dsp_core import NodeIds


class SettingsUpgradeV5(ISettingsUpgradeStep):
    """The number of the graphics card becomes a device."""

    # Written down here: a later change of the denoise node must not change what this step does.
    OLD_KEY_ADAPTER: str = "adapter"
    KEY_MODEL: str = "model"
    KEY_DEVICE: str = "device"
    MODEL_INWORLD: str = "inworld"
    DEVICE_ANY_CARD: str = "gpu"
    DEVICE_AUTO: str = "auto"

    @staticmethod
    def s_Upgrade(document: dict[str, object]) -> bool:
        """Turn "adapter" into "device"; existing users are not asked the first-start question."""
        try:
            raw_nodes = document.get(SettingsJsonKeys.NODES)
            if isinstance(raw_nodes, dict) and not SettingsUpgradeV5.c_NameDenoiseDevice(raw_nodes):
                return False
            raw_global = document.get(SettingsJsonKeys.GLOBAL)
            if isinstance(raw_global, dict):
                raw_global.setdefault(SettingsJsonKeys.USAGE_PROFILE, UsageProfile.SKIPPED.value)
            return True
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def c_NameDenoiseDevice(raw_nodes: dict[str, object]) -> bool:
        """The card number becomes a device: Inworld keeps a graphics card, the rest is Automatic.

        DPDFNet, which used to run on the card, now runs on the processor.
        """
        try:
            step = SettingsUpgradeV5
            for entry in SettingsUpgradeHelper.s_NodeEntries(raw_nodes, NodeIds.DENOISE):
                params = entry.get(SettingsJsonKeys.PARAMS)
                if not isinstance(params, dict):
                    continue
                params.pop(step.OLD_KEY_ADAPTER, None)
                on_card = params.get(step.KEY_MODEL) == step.MODEL_INWORLD
                params.setdefault(
                    step.KEY_DEVICE, step.DEVICE_ANY_CARD if on_card else step.DEVICE_AUTO
                )
            return True
        except Exception as exc:
            raise RuntimeError("Failed to upgrade the denoise device") from exc
        finally:
            pass
