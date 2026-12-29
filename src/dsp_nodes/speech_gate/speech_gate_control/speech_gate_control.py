"""What the settings of a speech gate mean for its decision engine and its output stage."""

import math

from src.dsp_core import DspBaseConstants
from src.dsp_math import DspUnitConverter
from src.dsp_nodes.speech_gate.enums import FailPolicy, GateOutputMode
from src.dsp_nodes.speech_gate.gate_output_stage import GateOutputStage
from src.dsp_nodes.speech_gate.speech_decision_engine import SpeechDecisionEngine
from src.dsp_nodes.speech_gate.speech_gate_constants import SpeechGateConstants
from src.dsp_nodes.speech_gate.speech_gate_param_keys import SpeechGateParamKeys
from src.dsp_nodes.speech_gate.speech_gate_parameter_config import SpeechGateParameterConfig


class SpeechGateControl:
    """Applies the settings and says where the gate has to be; it processes no sound."""

    def __init__(
        self,
        config: SpeechGateParameterConfig,
        engine: SpeechDecisionEngine,
        output: GateOutputStage,
    ) -> None:
        """Bind the settings to the two parts they configure."""
        try:
            self.__m_config: SpeechGateParameterConfig = config
            self.__m_engine: SpeechDecisionEngine = engine
            self.__m_output: GateOutputStage = output
            self.__m_sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE
        except Exception as exc:
            raise RuntimeError("Failed to initialize SpeechGateControl") from exc
        finally:
            pass

    def m_configure_rate(self, sample_rate: int) -> bool:
        """(Re)build rate-dependent state: delay capacity, worker resampler, fades."""
        try:
            self.__m_sample_rate = sample_rate
            longest_ms = SpeechGateConstants.MAX_LOOKAHEAD_MS
            longest = DspUnitConverter.s_MsToSamples(longest_ms, sample_rate)
            delay_ok = self.__m_output.m_configure_delay(longest)
            rate_ok = self.__m_engine.m_configure_rate(sample_rate, self.__m_config)
            return self.m_apply_settings() and delay_ok and rate_ok
        except Exception:
            return False
        finally:
            pass

    def m_apply_settings(self) -> bool:
        """Push decision parameters to the engine and ramp times to the fade."""
        try:
            config = self.__m_config
            fade_ok = self.__m_output.m_configure_fade(
                self.__m_sample_rate,
                config.m_get(SpeechGateParamKeys.ATTACK_MS),
                config.m_get(SpeechGateParamKeys.RELEASE_MS),
                config.m_get(SpeechGateParamKeys.FLOOR_DB),
            )
            return self.__m_engine.m_configure(config) and fade_ok
        except Exception:
            return False
        finally:
            pass

    def m_get_geometry(self) -> tuple[int, GateOutputMode]:
        """Return the settings that move the sound in time: lookahead in ms and mode."""
        try:
            return self.__m_config.m_lookahead_ms, self.__m_config.m_gate_mode
        except Exception as exc:
            raise RuntimeError("Reading the geometry of the speech gate failed") from exc
        finally:
            pass

    def m_get_delay_samples(self) -> int:
        """Lookahead L in samples in GATE mode, 0 in OBSERVE."""
        try:
            if self.__m_config.m_gate_mode == GateOutputMode.OBSERVE:
                return 0
            return DspUnitConverter.s_MsToSamples(
                self.__m_config.m_lookahead_ms, self.__m_sample_rate
            )
        except Exception:
            return 0
        finally:
            pass

    def m_get_start_samples(self) -> int:
        """Samples an emptied gate needs until it has sound and could have opened on speech.

        That is the lookahead, or the hops of the warm-up and of the minimum speech time when
        they take longer, with one hop for the detector to begin. OBSERVE needs none.
        """
        try:
            if self.__m_config.m_gate_mode == GateOutputMode.OBSERVE:
                return 0
            hop_ms = self.__m_engine.m_get_host().m_get_hop_ms()
            onset_hops = math.ceil(self.__m_config.m_get(SpeechGateParamKeys.ONSET_MS) / hop_ms)
            hops = self.__m_engine.m_get_warmup() + onset_hops + 1
            decided = DspUnitConverter.s_MsToSamples(hops * hop_ms, self.__m_sample_rate)
            return max(self.m_get_delay_samples(), decided)
        except Exception:
            return self.m_get_delay_samples()
        finally:
            pass

    def m_apply_geometry(self) -> bool:
        """Switch the delay tap and output mode (only while the gain rests at the floor)."""
        try:
            mode, delay_samples = self.__m_config.m_gate_mode, self.m_get_delay_samples()
            return self.__m_output.m_apply_geometry(mode, delay_samples)
        except Exception:
            return False
        finally:
            pass

    def m_follow_geometry(self, is_fresh: bool) -> bool:
        """Lookahead or mode changed: apply now on a fresh node, else fade out first (KD-005)."""
        try:
            if not is_fresh:
                return self.__m_output.m_request_geometry()
            return self.m_start() and self.m_apply_geometry()
        except Exception:
            return False
        finally:
            pass

    def m_start(self) -> bool:
        """Put a fresh or warming-up gate where it starts: open for fail-open or OBSERVE."""
        try:
            fail_open = self.__m_config.m_fail_policy == FailPolicy.FAIL_OPEN
            is_observing = self.__m_config.m_gate_mode == GateOutputMode.OBSERVE
            return self.__m_output.m_jump_to(fail_open or is_observing)
        except Exception:
            return False
        finally:
            pass

    def m_wants_open(self, is_faulted: bool) -> bool:
        """Where the gate has to be: open in OBSERVE, the fail policy while faulted or warming."""
        try:
            if self.__m_config.m_gate_mode == GateOutputMode.OBSERVE:
                return True
            if is_faulted or self.__m_engine.m_get_warmup() > 0:
                return self.__m_config.m_fail_policy == FailPolicy.FAIL_OPEN
            return self.__m_engine.m_is_open()
        except Exception:
            return True
        finally:
            pass

    def m_follow_fault(self) -> bool:
        """After failed blocks: a gate that was muted decides anew before it opens.

        One that let the sound through keeps its decision, or a voice would get a hole.
        """
        try:
            if self.__m_config.m_fail_policy == FailPolicy.FAIL_OPEN:
                return True
            return self.__m_engine.m_forget_decision()
        except Exception:
            return False
        finally:
            pass

    def m_close_and_empty(self) -> bool:
        """Forget the decision, drop the delayed sound and rest closed (open in OBSERVE, KD-036)."""
        try:
            done = [self.__m_engine.m_forget_decision(), self.__m_output.m_clear_delay()]
            done.append(self.m_apply_geometry())
            is_observing = self.__m_config.m_gate_mode == GateOutputMode.OBSERVE
            return self.__m_output.m_jump_to(is_observing) and all(done)
        except Exception:
            return False
        finally:
            pass
