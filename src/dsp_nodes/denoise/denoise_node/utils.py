"""Block helpers of DenoiseNode."""

import numpy as np

from src.dsp_math import DryWetMixer, DspUnitConverter
from src.dsp_nodes.denoise.denoise_constants import DenoiseConstants
from src.dsp_nodes.denoise.denoise_param_keys import DenoiseParamKeys
from src.dsp_nodes.denoise.denoise_parameter_config import DenoiseParameterConfig
from src.dsp_nodes.denoise.enums import DenoiseFailPolicy


def Denoise_Dry_Gain(limit_db: float) -> float:
    """Return how much microphone stays: 10^(-limit/20), and nothing at the maximum."""
    try:
        if limit_db >= DenoiseConstants.MAX_LIMIT_DB:
            return 0.0
        return float(DspUnitConverter.s_DbToLinear(-limit_db))
    except Exception:
        return 0.0
    finally:
        pass


def Denoise_Apply_Mix(mixer: DryWetMixer, parameters: dict[str, object], immediate: bool) -> bool:
    """Hand the mix settings to the mixer."""
    try:
        limit = DenoiseParameterConfig.s_Number(parameters, DenoiseParamKeys.LIMIT)
        mixer.m_set_dry_gain(Denoise_Dry_Gain(limit), immediate)
        policy = DenoiseParameterConfig.s_Text(parameters, DenoiseParamKeys.FAIL_POLICY)
        return mixer.m_set_mute(policy == DenoiseFailPolicy.MUTE.value)
    except Exception:
        return False
    finally:
        pass


def Denoise_Play_Without_Engine(
    audio_buffer: np.ndarray, silence: np.ndarray, mixer: DryWetMixer, silent: bool
) -> np.ndarray:
    """Pass the microphone, or silence; the mixer joins the next block to what played here."""
    try:
        if silent:
            silence.fill(0.0)
            mixer.m_hold(0.0)
            return silence
        mixer.m_hold(float(audio_buffer[-1]))
        return audio_buffer
    except Exception:
        return audio_buffer
    finally:
        pass
