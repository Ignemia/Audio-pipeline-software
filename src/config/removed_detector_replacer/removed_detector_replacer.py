"""Puts Silero in the place of a saved speech detector that the app no longer has."""

from copy import deepcopy

from src.config.settings_json_keys import SettingsJsonKeys
from src.config.settings_schema_constants import SettingsSchemaConstants
from src.config.settings_upgrade_helper import SettingsUpgradeHelper
from src.dsp_core import NodeIds
from src.dsp_nodes.speech_gate import SpeechGateConstants, SpeechGateParamKeys, VadBackendId


class RemovedDetectorReplacer:
    """Works for a settings document of any version, also for one without a version."""

    @staticmethod
    def s_Replace(document: dict[str, object]) -> tuple[dict[str, object], bool]:
        """Return the document with Silero for the removed detector, and whether it named it.

        The model file of the removed detector is of no use to Silero, so its path goes too.
        The given document is never changed.
        """
        try:
            if not RemovedDetectorReplacer.c_FindParams(document):
                return (document, False)
            replaced = deepcopy(document)
            for params in RemovedDetectorReplacer.c_FindParams(replaced):
                params[SpeechGateParamKeys.BACKEND] = VadBackendId.SILERO_ONNX.value
                if SpeechGateParamKeys.MODEL_PATH in params:
                    params[SpeechGateParamKeys.MODEL_PATH] = SpeechGateConstants.DEFAULT_MODEL_PATH
            return (replaced, True)
        except Exception as exc:
            raise RuntimeError("Failed to replace the removed speech detector") from exc
        finally:
            pass

    @staticmethod
    def c_FindParams(document: dict[str, object]) -> list[dict[str, object]]:
        """Return the speech gate parameters that name the removed detector."""
        try:
            nodes = document.get(SettingsJsonKeys.NODES)
            if not isinstance(nodes, dict):
                return []
            found: list[dict[str, object]] = []
            for entry in SettingsUpgradeHelper.s_NodeEntries(nodes, NodeIds.SPEECH_GATE):
                params = entry.get(SettingsJsonKeys.PARAMS)
                if not isinstance(params, dict):
                    continue
                name = params.get(SpeechGateParamKeys.BACKEND)
                if (
                    isinstance(name, str)
                    and name.strip().lower() == SettingsSchemaConstants.REMOVED_DETECTOR
                ):
                    found.append(params)
            return found
        except Exception as exc:
            raise RuntimeError("Failed to look for the removed speech detector") from exc
        finally:
            pass
