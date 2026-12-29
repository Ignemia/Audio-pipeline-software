"""Canonical parameter keys of NoiseGateNode in REST payloads and saved settings."""


class GateParamKeys:
    """Canonical parameter keys of REST payloads and saved settings."""

    THRESH: str = "thresh"
    CLOSE_THRESH: str = "closeThresh"
    ATTACK: str = "attack"
    HOLD: str = "hold"
    RELEASE: str = "release"
    FLOOR: str = "floor"
    DETECT_MODE: str = "detectMode"
    SIDECHAIN_ENABLED: str = "sidechainEnabled"
    SIDECHAIN_HPF_HZ: str = "sidechainHpfHz"
    SIDECHAIN_LPF_HZ: str = "sidechainLpfHz"
    RMS_WINDOW_MS: str = "rmsWindowMs"
    AUTO_FLOOR_MARGIN: str = "autoFloorMargin"
    LOOKAHEAD_MS: str = "lookaheadMs"

