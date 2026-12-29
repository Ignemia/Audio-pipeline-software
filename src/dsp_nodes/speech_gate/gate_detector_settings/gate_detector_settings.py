"""The detector settings of one speech gate: check, switch, store, restore and sync."""

from collections.abc import Mapping
from typing import ClassVar

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_nodes.speech_gate.speech_decision_engine import SpeechDecisionEngine
from src.dsp_nodes.speech_gate.speech_gate_constants import SpeechGateConstants
from src.dsp_nodes.speech_gate.speech_gate_param_keys import SpeechGateParamKeys
from src.dsp_nodes.speech_gate.speech_gate_parameter_config import SpeechGateParameterConfig


class GateDetectorSettings:
    """Takes over backend and modelPath in one step: a model fits one backend only.

    Owns the three places a choice has to reach: the engine, the settings and the stored values.
    """

    KEYS: ClassVar[tuple[str, ...]] = (SpeechGateParamKeys.BACKEND, SpeechGateParamKeys.MODEL_PATH)

    def __init__(
        self,
        engine: SpeechDecisionEngine,
        config: SpeechGateParameterConfig,
        stored: dict[str, object],
    ) -> None:
        """Bind the engine, the settings and the stored values of one gate."""
        try:
            self.__m_engine: SpeechDecisionEngine = engine
            self.__m_cfg: SpeechGateParameterConfig = config
            self.__m_stored: dict[str, object] = stored
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize GateDetectorSettings: {exc}") from exc
        finally:
            pass

    def m_owns(self, param_name: str) -> bool:
        """Return True when this setting names the detector."""
        try:
            return param_name in GateDetectorSettings.KEYS
        except Exception:
            return False
        finally:
            pass

    def m_switch(
        self, wanted: Mapping[str, object], is_restored: bool = False
    ) -> ServiceResult[bool]:
        """Take over the detector settings among wanted; the other keys are left alone.

        is_restored keeps a saved choice whose model is missing and runs a stand-in (KD-039).
        """
        try:
            changes: dict[str, object] = {}
            for key in GateDetectorSettings.KEYS:
                if key not in wanted:
                    continue
                check = self.__m_cfg.m_validate(key, wanted[key])
                if check.m_is_err():
                    return check.m_as_error(False)
                changes[key] = check.m_get_data()
            host = self.__m_engine.m_get_host()
            if not is_restored:
                switched = host.m_switch_backend(changes, self.__m_cfg)
                if switched.m_is_err():
                    return switched
            for key, value in changes.items():
                if not self.__m_cfg.m_commit(key, value, self.__m_stored):
                    failed = SpeechGateConstants.MSG_STORE_FAILED
                    return ServiceResult.s_Err(failed, StatusCode.ERROR, False)
            if is_restored and changes and not host.m_restore_backend(self.__m_cfg):
                failed = SpeechGateConstants.MSG_BACKEND_SWITCH_FAILED
                return ServiceResult.s_Err(failed, StatusCode.ERROR, False)
            return ServiceResult.s_Ok(True, "")
        except Exception as exc:
            failed = f"{SpeechGateConstants.MSG_BACKEND_SWITCH_FAILED}: {exc}"
            return ServiceResult.s_Err(failed, StatusCode.ERROR, False)
        finally:
            pass

    def m_sync(self, wanted: Mapping[str, object]) -> bool:
        """Take over another gate's detector settings when they differ; True when they hold.

        Equal settings can still run another detector (a change missed while audio ran): that
        is made good here.
        """
        try:
            keys = GateDetectorSettings.KEYS
            if all(wanted.get(key) == self.__m_stored.get(key) for key in keys):
                return self.__m_engine.m_get_host().m_repair_runner(self.__m_cfg)
            return self.m_switch(wanted, is_restored=True).m_is_ok()
        except Exception:
            return False
        finally:
            pass
