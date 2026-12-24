"""High-pass filter preset catalog (1:1 with frontend/webapp/src/constants/nodePresets.ts)."""

from typing import ClassVar

from src.common import PresetCatalog
from src.dsp_nodes.highpass.enums import HpfPresetId, HpfSlopeOrder
from src.dsp_nodes.highpass.hpf_constants import HpfConstants
from src.dsp_nodes.highpass.hpf_param_keys import HpfParamKeys


class HpfPresetCatalog(PresetCatalog):
    """Three calibrated high-pass presets; each sets the neutral Q too, so none is kept (KD-022)."""

    PRESETS: ClassVar[dict[str, dict[str, object]]] = {
        HpfPresetId.CLOSE.value: {
            HpfParamKeys.CUTOFF: 85.0,
            HpfParamKeys.SLOPE: HpfSlopeOrder.ORDER_3.value,
            HpfParamKeys.Q_FACTOR: HpfConstants.DEFAULT_Q_FACTOR,
        },
        HpfPresetId.FAR.value: {
            HpfParamKeys.CUTOFF: 65.0,
            HpfParamKeys.SLOPE: HpfSlopeOrder.ORDER_2.value,
            HpfParamKeys.Q_FACTOR: HpfConstants.DEFAULT_Q_FACTOR,
        },
        HpfPresetId.HEAVY_DESK.value: {
            HpfParamKeys.CUTOFF: 110.0,
            HpfParamKeys.SLOPE: HpfSlopeOrder.ORDER_4.value,
            HpfParamKeys.Q_FACTOR: HpfConstants.DEFAULT_Q_FACTOR,
        },
    }
