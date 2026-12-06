"""Calibrated Noise Gate preset catalog matching docs/dsp_research/noise_gate.md."""

from typing import ClassVar

from src.dsp_nodes.gate.gate_param_keys import GateParamKeys


class GatePresetCatalog:
    """Five literature-backed Noise Gate presets matching docs/dsp_research/noise_gate.md."""

    PRESETS: ClassVar[dict[str, dict[str, object]]] = {
        "close_quiet": {
            GateParamKeys.THRESH: -42.0,
            GateParamKeys.CLOSE_THRESH: -48.0,
            GateParamKeys.ATTACK: 2.0,
            GateParamKeys.HOLD: 60.0,
            GateParamKeys.RELEASE: 140.0,
            GateParamKeys.FLOOR: -18.0,
            GateParamKeys.SIDECHAIN_HPF_HZ: 120.0,
            GateParamKeys.SIDECHAIN_LPF_HZ: 6000.0,
            GateParamKeys.RMS_WINDOW_MS: 15.0,
            GateParamKeys.AUTO_FLOOR_MARGIN: True,
        },
        "close_noisy": {
            GateParamKeys.THRESH: -36.0,
            GateParamKeys.CLOSE_THRESH: -44.0,
            GateParamKeys.ATTACK: 1.5,
            GateParamKeys.HOLD: 40.0,
            GateParamKeys.RELEASE: 110.0,
            GateParamKeys.FLOOR: -40.0,
            GateParamKeys.SIDECHAIN_HPF_HZ: 280.0,
            GateParamKeys.SIDECHAIN_LPF_HZ: 4500.0,
            GateParamKeys.RMS_WINDOW_MS: 15.0,
            GateParamKeys.AUTO_FLOOR_MARGIN: True,
        },
        "close_construction": {
            GateParamKeys.THRESH: -32.0,
            GateParamKeys.CLOSE_THRESH: -40.0,
            GateParamKeys.ATTACK: 1.5,
            GateParamKeys.HOLD: 35.0,
            GateParamKeys.RELEASE: 90.0,
            GateParamKeys.FLOOR: -80.0,
            GateParamKeys.SIDECHAIN_HPF_HZ: 300.0,
            GateParamKeys.SIDECHAIN_LPF_HZ: 4200.0,
            GateParamKeys.RMS_WINDOW_MS: 15.0,
            GateParamKeys.AUTO_FLOOR_MARGIN: True,
        },
        "far_quiet": {
            GateParamKeys.THRESH: -44.0,
            GateParamKeys.CLOSE_THRESH: -50.0,
            GateParamKeys.ATTACK: 2.0,
            GateParamKeys.HOLD: 80.0,
            GateParamKeys.RELEASE: 160.0,
            GateParamKeys.FLOOR: -18.0,
            GateParamKeys.SIDECHAIN_HPF_HZ: 250.0,
            GateParamKeys.SIDECHAIN_LPF_HZ: 4500.0,
            GateParamKeys.RMS_WINDOW_MS: 15.0,
            GateParamKeys.AUTO_FLOOR_MARGIN: True,
        },
        "far_noisy": {
            GateParamKeys.THRESH: -38.0,
            GateParamKeys.CLOSE_THRESH: -46.0,
            GateParamKeys.ATTACK: 1.8,
            GateParamKeys.HOLD: 60.0,
            GateParamKeys.RELEASE: 120.0,
            GateParamKeys.FLOOR: -40.0,
            GateParamKeys.SIDECHAIN_HPF_HZ: 280.0,
            GateParamKeys.SIDECHAIN_LPF_HZ: 4500.0,
            GateParamKeys.RMS_WINDOW_MS: 15.0,
            GateParamKeys.AUTO_FLOOR_MARGIN: True,
        },
    }

