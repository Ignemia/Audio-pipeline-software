"""Upgrades settings of schema 5 to 6."""

from src.config.enums import UsageProfile
from src.config.i_settings_upgrade_step import ISettingsUpgradeStep
from src.config.settings_json_keys import SettingsJsonKeys
from src.config.settings_upgrade_helper import SettingsUpgradeHelper
from src.dsp_core import NodeIds
from src.dsp_inference import InferenceDeviceKey
from src.dsp_nodes.denoise import DenoiseConstants, DenoiseEngineId, DenoiseParamKeys


class SettingsUpgradeV5(ISettingsUpgradeStep):
    """The number of the graphics card becomes a device."""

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
            for entry in SettingsUpgradeHelper.s_NodeEntries(raw_nodes, NodeIds.DENOISE):
                params = entry.get(SettingsJsonKeys.PARAMS)
                if not isinstance(params, dict):
                    continue
                params.pop(DenoiseConstants.LEGACY_ADAPTER_KEY, None)
                on_card = params.get(DenoiseParamKeys.MODEL) == DenoiseEngineId.INWORLD.value
                device = InferenceDeviceKey.ANY_CARD if on_card else InferenceDeviceKey.AUTO
                params.setdefault(DenoiseParamKeys.DEVICE, device.value)
            return True
        except Exception as exc:
            raise RuntimeError("Failed to upgrade the denoise device") from exc
        finally:
            pass
