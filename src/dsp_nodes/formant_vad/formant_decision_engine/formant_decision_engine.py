"""From audio to one steady open/closed decision for all outputs of the node."""

import time

import numpy as np

from src.dsp_core import DspLog, VoiceActivityState, VoiceKind
from src.dsp_math import FormantBandConstants
from src.dsp_nodes.formant_vad.formant_decision import FormantDecision
from src.dsp_nodes.formant_vad.formant_detector import FormantDetector
from src.dsp_nodes.formant_vad.formant_vad_constants import FormantVadConstants as K
from src.dsp_nodes.formant_vad.formant_vad_param_keys import FormantVadParamKeys as P
from src.dsp_nodes.voice_gate_common import (
    SpeechGateStateMachine,
    SpeechLevelGate,
    SpeechProbabilitySmoother,
    VoiceGateConstants,
    VoiceGateParameterConfig,
)


class FormantDecisionEngine:
    """Detector, minimum level, smoothing and state machine, all inside the DSP thread.

    One hop costs well under 0.1 ms, so unlike the Speech Gate there is no worker thread and the
    decision always belongs to exactly the audio it was made from.
    """

    LOG_SLOT: int = DspLog.s_RegisterComponent("formant_vad_engine")
    HOP_MS: float = (
        VoiceGateConstants.MS_PER_S
        * FormantBandConstants.HOP_SAMPLES
        / FormantBandConstants.SAMPLE_RATE
    )

    def __init__(self, detector: FormantDetector) -> None:
        """Bind the detector and build the shared decision parts."""
        try:
            self.__m_detector: FormantDetector = detector
            self.__m_level: SpeechLevelGate = SpeechLevelGate()
            self.__m_smoother: SpeechProbabilitySmoother = SpeechProbabilitySmoother()
            self.__m_fsm: SpeechGateStateMachine = SpeechGateStateMachine()
            self.__m_warmup: int = K.WARMUP_HOPS
            self.__m_probability: float = 0.0
            self.__m_inference_us: float = 0.0
            self.__m_failed: bool = False
            self.__m_decision: FormantDecision = FormantDecision()
            self.__m_kind: VoiceKind = VoiceKind.NONE
            self.__m_next_kind: VoiceKind = VoiceKind.NONE
            self.__m_next_ms: float = 0.0  # for how long the next kind has been heard
        except Exception as exc:
            raise RuntimeError("Failed to initialize FormantDecisionEngine") from exc
        finally:
            pass

    def m_configure_rate(self, sample_rate: int, config: VoiceGateParameterConfig) -> bool:
        """Set the host sample rate; detector and level start over."""
        try:
            level_ok = self.__m_level.m_configure(sample_rate, config.m_get(P.MIN_LEVEL_DB))
            return self.__m_detector.m_configure(sample_rate) and level_ok
        except Exception:
            return False
        finally:
            pass

    def m_configure(self, config: VoiceGateParameterConfig) -> bool:
        """Push thresholds, times, smoothing and minimum level."""
        try:
            self.__m_fsm.m_configure(
                config.m_get(P.ON_THRESH),
                config.m_get(P.OFF_THRESH),
                config.m_get(P.ONSET_MS),
                config.m_get(P.MIN_HOLD_MS),
                config.m_get(P.HANGOVER_MS),
            )
            self.__m_smoother.m_configure(config.m_get(P.SMOOTH_MS), self.HOP_MS)
            return self.__m_level.m_set_threshold(config.m_get(P.MIN_LEVEL_DB))
        except Exception:
            return False
        finally:
            pass

    def m_run(self, audio: np.ndarray, count: int) -> int:
        """Detect on audio[:count] and step the state machine once per finished hop.

        A crash inside the detector is latched until the next reset. Most blocks finish no hop, so
        without the latch the gate would alternate between its fallback and a closed gate.
        """
        try:
            self.__m_level.m_update(audio, count)
            if self.__m_failed:
                return 0
            started = time.perf_counter_ns()
            hops = self.__m_detector.m_run(audio, count)
            if hops > 0:
                self.__m_inference_us = (time.perf_counter_ns() - started) / 1000.0 / hops
            for hop in range(hops):
                self.__m_decision = self.__m_detector.m_get_decision(hop)
                self.__m_on_hop(self.__m_decision)
            return hops
        except Exception as exc:
            self.__m_failed = True
            DspLog.s_RtException(self.LOG_SLOT, exc)
            return 0
        finally:
            pass

    def __m_on_hop(self, decision: FormantDecision) -> bool:
        """Apply the level condition, smooth, then step the state machine after the warm-up."""
        try:
            level_checked = self.__m_level.m_apply(
                decision.m_open_probability, self.__m_fsm.m_is_open()
            )
            self.__m_probability = self.__m_smoother.m_step(level_checked)
            if self.__m_warmup > 0:
                self.__m_warmup -= 1
                return True
            self.__m_fsm.m_step(self.__m_probability, self.HOP_MS)
            return self.__m_follow_kind(decision.m_kind_probabilities)
        except Exception:
            raise
        finally:
            pass

    def __m_follow_kind(self, probabilities: np.ndarray) -> bool:
        """Take over the likeliest kind: at once after opening, later when it has lasted."""
        try:
            if not self.__m_fsm.m_is_open():
                self.__m_kind = self.__m_next_kind = VoiceKind.NONE
                self.__m_next_ms = 0.0
                return True
            place = int(probabilities.argmax())
            heard = VoiceKind(place + 1)
            if probabilities[place] <= K.KIND_SURE or heard == self.__m_kind:
                self.__m_next_kind, self.__m_next_ms = self.__m_kind, 0.0
                return True
            if heard != self.__m_next_kind:
                self.__m_next_kind, self.__m_next_ms = heard, 0.0
            self.__m_next_ms += self.HOP_MS
            if self.__m_kind == VoiceKind.NONE or self.__m_next_ms >= K.KIND_HOLD_MS:
                self.__m_kind, self.__m_next_ms = heard, 0.0
            return True
        except Exception:
            raise
        finally:
            pass

    def m_get_voice_kind(self) -> VoiceKind:
        """Return the steady kind of voice; NONE while closed or not known yet."""
        try:
            return self.__m_kind
        except Exception:
            return VoiceKind.NONE
        finally:
            pass

    def m_is_ready(self) -> bool:
        """Return True once a model is loaded."""
        try:
            return self.__m_detector.m_is_ready()
        except Exception:
            return False
        finally:
            pass

    def m_is_faulted(self) -> bool:
        """Return True without a model or after a detector crash (until the next reset)."""
        try:
            return self.__m_failed or not self.__m_detector.m_is_ready()
        except Exception:
            return True
        finally:
            pass

    def m_is_open(self) -> bool:
        """Return the steady decision."""
        try:
            return self.__m_fsm.m_is_open()
        except Exception:
            return False
        finally:
            pass

    def m_get_state(self) -> VoiceActivityState:
        """Return the state machine phase."""
        try:
            return self.__m_fsm.m_get_state()
        except Exception:
            return VoiceActivityState.SILENT
        finally:
            pass

    def m_get_probability(self) -> float:
        """Return the smoothed activation."""
        try:
            return self.__m_probability
        except Exception:
            return 0.0
        finally:
            pass

    def m_get_decision(self) -> FormantDecision:
        """Return the newest network decision (formant bands; live object)."""
        try:
            return self.__m_decision
        except Exception as exc:
            raise RuntimeError("Formant decision unavailable") from exc
        finally:
            pass

    def m_get_warmup(self) -> int:
        """Return the hops left before decisions count."""
        try:
            return self.__m_warmup
        except Exception:
            return 0
        finally:
            pass

    def m_get_inference_us(self) -> float:
        """Return the time one hop took in the last block that finished a hop."""
        try:
            return self.__m_inference_us
        except Exception:
            return 0.0
        finally:
            pass

    def m_get_input_level_db(self) -> float:
        """Return the measured input level."""
        try:
            return self.__m_level.m_get_level_db()
        except Exception:
            return VoiceGateConstants.LEVEL_FLOOR_DB
        finally:
            pass

    def m_is_level_open(self) -> bool:
        """Return True while the input is above the minimum level."""
        try:
            return self.__m_level.m_is_level_open(self.__m_fsm.m_is_open())
        except Exception:
            return False
        finally:
            pass

    def m_reset(self) -> bool:
        """Forget audio, decision and level; the warm-up starts again."""
        try:
            self.__m_level.m_reset()
            self.__m_smoother.m_reset(0.0)
            self.__m_fsm.m_reset()
            self.__m_warmup = K.WARMUP_HOPS
            self.__m_probability = 0.0
            self.__m_kind = self.__m_next_kind = VoiceKind.NONE
            self.__m_next_ms = 0.0
            self.__m_failed = False
            return self.__m_detector.m_reset()
        except Exception:
            return False
        finally:
            pass
