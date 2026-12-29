"""The slider ranges of the node dialogs are the limits of the nodes."""

from src.dsp_nodes.aec.aec_constants import AecConstants
from src.dsp_nodes.gate.gate_constants import GateConstants
from src.dsp_nodes.highpass import HpfConstants
from src.dsp_nodes.io_common import IoNodeConstants
from src.dsp_nodes.speech_gate.speech_gate_constants import SpeechGateConstants
from src.dsp_output_controls import LevelStageConstants
from tests.support.webapp_module_runner import WebappModuleRunner

PAGE_RANGES_SCRIPT = """
const ui = {
  ...await import('./src/constants/gateUiConstants.ts'),
  ...await import('./src/constants/speechGateUiConstants.ts'),
  ...await import('./src/constants/aecUiConstants.ts'),
  ...await import('./src/constants/hpfUiConstants.ts'),
  ...await import('./src/constants/ioUiConstants.ts'),
};
const sliders = (type) => Object.fromEntries(
  Object.entries(type).filter(([name]) => name.endsWith('_SLIDER')),
);
process.stdout.write(JSON.stringify({
  gate: sliders(ui.GateUiConstants),
  speech_gate: sliders(ui.SpeechGateUiConstants),
  aec: sliders(ui.AecUiConstants),
  hpf: sliders(ui.HpfUiConstants),
  io: sliders({ ...ui.IoUiConstants, CAP_SLIDER: undefined }),
  io_cap: { CAP_SLIDER: ui.IoUiConstants.CAP_SLIDER },
}));
"""
BACKENDS = {
    "gate": GateConstants,
    "speech_gate": SpeechGateConstants,
    "aec": AecConstants,
    "hpf": HpfConstants,
    "io": IoNodeConstants,
    "io_cap": LevelStageConstants,
}
# Page slider -> the names of the node's lowest and highest value.
FULL_RANGES = {
    "gate": {
        "THRESH": ("MIN_THRESH_DB", "MAX_THRESH_DB"),
        "FLOOR": ("MIN_FLOOR_DB", "MAX_FLOOR_DB"),
        "ATTACK": ("MIN_ATTACK_MS", "MAX_ATTACK_MS"),
        "LOOKAHEAD": ("MIN_LOOKAHEAD_MS", "MAX_LOOKAHEAD_MS"),
        "HOLD": ("MIN_HOLD_MS", "MAX_HOLD_MS"),
        "RELEASE": ("MIN_RELEASE_MS", "MAX_RELEASE_MS"),
        "RMS_WINDOW": ("MIN_RMS_WINDOW_MS", "MAX_RMS_WINDOW_MS"),
        "SIDECHAIN_HPF": ("MIN_SIDECHAIN_HPF_HZ", "MAX_SIDECHAIN_HPF_HZ"),
        "SIDECHAIN_LPF": ("MIN_SIDECHAIN_LPF_HZ", "MAX_SIDECHAIN_LPF_HZ"),
    },
    "speech_gate": {
        "SENSITIVITY": ("MIN_SENSITIVITY", "MAX_SENSITIVITY"),
        "MIN_LEVEL": ("MIN_LEVEL_OFF_DB", "MAX_LEVEL_DB"),
        "HANGOVER": ("MIN_HANGOVER_MS", "MAX_HANGOVER_MS"),
        "ON_THRESH": ("MIN_ON_THRESH", "MAX_ON_THRESH"),
        "OFF_THRESH": ("MIN_OFF_THRESH", "MAX_OFF_THRESH"),
        "SMOOTH": ("MIN_SMOOTH_MS", "MAX_SMOOTH_MS"),
        "MIN_HOLD": ("MIN_HOLD_MS", "MAX_HOLD_MS"),
        "ATTACK": ("MIN_ATTACK_MS", "MAX_ATTACK_MS"),
        "RELEASE": ("MIN_RELEASE_MS", "MAX_RELEASE_MS"),
        "FLOOR": ("MIN_FLOOR_DB", "MAX_FLOOR_DB"),
    },
    "aec": {
        "TAIL": ("MIN_TAIL_MS", "MAX_TAIL_MS"),
        "MANUAL_DELAY": ("MIN_DELAY_MS", "MAX_DELAY_MS"),
        "STEP_SIZE": ("MIN_STEP_SIZE", "MAX_STEP_SIZE"),
        "DTD": ("MIN_DTD_SENS", "MAX_DTD_SENS"),
        "RES_DEPTH": ("MIN_RES_DEPTH_DB", "MAX_RES_DEPTH_DB"),
        "GAIN_FLOOR": ("MIN_GAIN_FLOOR_DB", "MAX_GAIN_FLOOR_DB"),
        "STRENGTH": ("MIN_AEC_STRENGTH", "MAX_AEC_STRENGTH"),
        "ROOM_RT60": ("MIN_RT60_MS", "MAX_RT60_MS"),
        "EARLY_REFLECT": ("MIN_EARLY_REFLECT_MS", "MAX_EARLY_REFLECT_MS"),
    },
    "hpf": {
        "CUTOFF": ("MIN_CUTOFF_HZ", "MAX_CUTOFF_HZ"),
        "Q": ("MIN_Q_FACTOR", "MAX_Q_FACTOR"),
    },
    "io": {
        "GAIN": ("MIN_GAIN_DB", "MAX_GAIN_DB"),
        "SMOOTH": ("MIN_SMOOTH_MS", "MAX_SMOOTH_MS"),
    },
    "io_cap": {"CAP": ("MIN_CAP_DB", "MAX_CAP_DB")},
}
# Basic sliders offer only a part of the node's range.
PART_RANGES = {
    ("gate", "BASIC_THRESH"): ("MIN_THRESH_DB", "MAX_THRESH_DB"),
    ("speech_gate", "BASIC_CLOSE_DELAY"): ("MIN_HANGOVER_MS", "MAX_HANGOVER_MS"),
}


class TestWebappSliderRanges:
    """A limit moved on one side would let the page offer what the node refuses."""

    def test_page_ranges_follow_the_node_limits(self) -> None:
        """Full sliders span the node's limits; Basic ones stay inside them."""
        try:
            page = WebappModuleRunner.s_Evaluate(PAGE_RANGES_SCRIPT)
            for node, sliders in page.items():
                parts = {name for part_node, name in PART_RANGES if part_node == node}
                shown = {name.removesuffix("_SLIDER") for name in sliders}
                assert shown == set(FULL_RANGES[node]) | parts, node
            for node, ranges in FULL_RANGES.items():
                for name, (lowest, highest) in ranges.items():
                    slider = page[node][f"{name}_SLIDER"]
                    assert slider["min"] == getattr(BACKENDS[node], lowest), (node, name)
                    assert slider["max"] == getattr(BACKENDS[node], highest), (node, name)
            for (node, name), (lowest, highest) in PART_RANGES.items():
                slider = page[node][f"{name}_SLIDER"]
                assert getattr(BACKENDS[node], lowest) <= slider["min"], (node, name)
                assert slider["max"] <= getattr(BACKENDS[node], highest), (node, name)
        except Exception:
            raise
        finally:
            pass
