"""The defaults that the webapp's help texts name equal the factory settings."""

import re
from typing import Any

from src.config.default_settings_factory import DefaultSettingsFactory
from tests.support.webapp_module_runner import WebappModuleRunner

# Help text key, node, and the words that name its factory default.
NAMED_DEFAULTS = (
    ("io_gain", "input", "Default: {trim:.1f} dB"),
    ("io_smooth", "input", "{gainSmoothMs:.1f} ms (Default)"),
    ("gate_thresh", "gate", "Default: {thresh:g} dB"),
    ("gate_close_thresh", "gate", "Default: {closeThresh:g} dB"),
    ("gate_hold", "gate", "Default: {hold:g} ms"),
    ("gate_release", "gate", "Default: {release:g} ms"),
    ("gate_floor", "gate", "{floor:g} dB (Default)"),
    ("gate_attack", "gate", "Default: {attack:.1f} ms"),
    ("gate_lookahead", "gate", "{lookaheadMs:g} ms (Default)"),
    ("gate_rms_window", "gate", "{rmsWindowMs:g} ms (Default)"),
    ("gate_sc_hpf", "gate", "{sidechainHpfHz:g} Hz (Default)"),
    ("gate_sc_lpf", "gate", "{sidechainLpfHz:g} Hz (Default)"),
    ("comp_attack", "comp", "Default: {attack:g} ms"),
    ("comp_makeup", "comp", "Default: {makeup:+.1f} dB"),
    ("comp_lookahead", "comp", "{lookahead:g} ms (Default)"),
    ("sgate_smoothing", "speech_gate", "{smoothMs:g} ms (Default)"),
    ("sgate_min_hold", "speech_gate", "{minHoldMs:g} ms (Default)"),
    ("sgate_attack", "speech_gate", "{attackMs:g} ms (Default)"),
    ("sgate_release", "speech_gate", "{releaseMs:g} ms (Default)"),
    ("comp_thresh", "comp", "Default: {thresh:g} dB"),
    ("comp_ratio", "comp", "Default: {ratio:g}:1"),
    ("comp_knee", "comp", "Default: {knee:g} dB"),
    ("comp_release", "comp", "Default: {release:g} ms"),
    ("comp_detect_mode", "comp", "{detectMode} (Default)"),
    ("comp_rms_window", "comp", "{rmsWindowMs:g} ms (Default)"),
    ("comp_sc_hpf", "comp", "{sidechainHpfHz:g} Hz (Default)"),
    ("sgate_sensitivity", "speech_gate", "{sensitivity:g} (Default)"),
    ("sgate_lookahead", "speech_gate", "{lookaheadMs:g} ms (Default"),
    ("sgate_min_level", "speech_gate", "Default: {minLevelDb:g} dBFS"),
    ("sgate_min_speech", "speech_gate", "(Default {onsetMs:g} ms)"),
    ("sgate_hangover", "speech_gate", "{hangoverMs:g} ms (Default)"),
    ("sgate_thresholds", "speech_gate", "Open {onThresh:.2f} / Close {offThresh:.2f} (Default)"),
    ("hpf_slope", "hpf", "{slope} (Default)"),
    ("hpf_q", "hpf", "{qFactor:g} (Default)"),
    ("lim_release", "limiter", "Default: {release:g} ms"),
    ("lim_lookahead", "limiter", "{lookahead:g} ms (Default)"),
    ("aec_strength", "aec", "{aecStrength}% (Default)"),
    ("aec_step", "aec", "{stepSize:g} (Default)"),
    ("aec_dtd", "aec", "Default: {dtdSensitivity:g}"),
    ("aec_res", "aec", "{resDepthDb:g} dB (Default)"),
    ("aec_floor", "aec", "Default: {gainFloorDb:g} dBFS"),
    ("aec_rt60", "aec", "{roomRt60Ms:g} ms (Default)"),
    ("aec_early", "aec", "Default: {earlyReflectMs:g} ms"),
)
NOT_INSIDE_A_NUMBER = r"(?<![\d.\-])"  # so that "0 ms" is not found in "20 ms"


class TestWebappHelpTextDefaults:
    """Numbers that the help texts hold a second time."""

    @staticmethod
    def c_HelpTexts() -> dict[str, Any]:
        """The help texts by their key, as the webapp holds them."""
        try:
            return WebappModuleRunner.s_Evaluate(
                """
                const { PARAM_CLARIFICATIONS } = await import('./src/constants/clarifications.ts');
                process.stdout.write(JSON.stringify(PARAM_CLARIFICATIONS));
                """
            )
        except Exception:
            raise
        finally:
            pass

    def test_named_defaults_are_the_factory_values(self) -> None:
        """A changed factory value has to reach the help text that names it."""
        try:
            texts = TestWebappHelpTextDefaults.c_HelpTexts()
            defaults = DefaultSettingsFactory.DEFAULT_NODE_PARAMS
            wrong = {
                key: (words.format(**defaults[node]), texts[key]["suggestions"])
                for key, node, words in NAMED_DEFAULTS
                if not re.search(
                    NOT_INSIDE_A_NUMBER + re.escape(words.format(**defaults[node])),
                    texts[key]["suggestions"],
                )
            }
            assert wrong == {}
        except Exception:
            raise
        finally:
            pass
