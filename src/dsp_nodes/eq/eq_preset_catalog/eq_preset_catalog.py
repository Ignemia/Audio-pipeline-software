"""Preset curves of the eq node."""

from typing import ClassVar

from src.dsp_nodes.eq.eq_constants import EqConstants
from src.dsp_nodes.eq.eq_param_keys import EqParamKeys


class EqPresetCatalog:
    """Ten-band curves mirrored by the webapp preset list."""

    GAINS: ClassVar[dict[str, tuple[float, ...]]] = {
        "close": (-14.0, -8.0, -5.0, -6.0, -2.0, 1.0, 4.0, 6.0, 2.5, 0.0),
        "far": (-6.0, 0.0, 5.5, 4.0, -5.0, -2.0, 3.0, 6.0, 2.0, -3.0),
        "broadcast": (-12.0, -6.0, 4.5, -4.5, -2.5, 0.0, 3.5, 6.0, 3.0, -1.0),
    }

    @staticmethod
    def s_GetPreset(preset_id: str) -> dict[str, object] | None:
        """Return a complete parameter set."""
        try:
            gains = EqPresetCatalog.GAINS.get(preset_id)
            if gains is None:
                return None
            count = len(gains)
            return {
                EqParamKeys.BAND_COUNT: count,
                EqParamKeys.FREQUENCIES: list(EqConstants.DEFAULT_FREQUENCIES),
                EqParamKeys.GAINS: list(gains),
                EqParamKeys.SLOPES: [0.0] * count,
                EqParamKeys.SLOPE_MANUAL: [0] * count,
            }
        except Exception:
            return None
        finally:
            pass
