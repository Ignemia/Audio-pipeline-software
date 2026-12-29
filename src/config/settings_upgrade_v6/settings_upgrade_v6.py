"""Upgrades settings of schema 6 to 7."""

from itertools import pairwise
from typing import ClassVar

from src.common import JsonNumber
from src.config.i_settings_upgrade_step import ISettingsUpgradeStep
from src.config.settings_json_keys import SettingsJsonKeys
from src.config.settings_schema_constants import SettingsSchemaConstants
from src.config.settings_upgrade_helper import SettingsUpgradeHelper
from src.dsp_core import NodeIds
from src.dsp_math import CurveType
from src.dsp_nodes.eq import EqConstants, EqParamKeys


class SettingsUpgradeV6(ISettingsUpgradeStep):
    """The equalizer starts flat and gets slopes."""

    OLD_GAINS: ClassVar[tuple[float, ...]] = (
        -14.0,
        -8.0,
        -5.0,
        -6.0,
        -2.0,
        1.0,
        4.0,
        6.0,
        2.5,
        0.0,
    )

    @staticmethod
    def s_Upgrade(document: dict[str, object]) -> bool:
        """Flatten the untouched old EQ curve, spread crowded bands and add slope lists."""
        try:
            raw_nodes = document.get(SettingsJsonKeys.NODES)
            return not isinstance(raw_nodes, dict) or SettingsUpgradeV6.c_UpgradeEqualizer(
                raw_nodes, SettingsUpgradeV6.OLD_GAINS
            )
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def c_UpgradeEqualizer(
        raw_nodes: dict[str, object],
        legacy_gains: tuple[float, ...],
    ) -> bool:
        """Flatten the old default, move crowded bands apart and add the slope lists.

        Settings without a list of gains stay as they are.
        """
        try:
            params = SettingsUpgradeHelper.s_FindNodeParams(raw_nodes, NodeIds.EQ)
            if params is None:
                return True
            gains = params.get(EqParamKeys.GAINS)
            if not isinstance(gains, list):
                return True
            SettingsUpgradeV6.c_FlattenOldDefault(raw_nodes, params, legacy_gains)
            spread = SettingsUpgradeV6.c_SpreadFrequencies(params.get(EqParamKeys.FREQUENCIES))
            if spread is not None:
                params[EqParamKeys.FREQUENCIES] = spread
            return SettingsUpgradeV6.c_AddSlopeLists(params, len(gains))
        except Exception as exc:
            raise RuntimeError("Failed to upgrade the equalizer") from exc
        finally:
            pass

    @staticmethod
    def c_FlattenOldDefault(
        raw_nodes: dict[str, object],
        params: dict[str, object],
        legacy_gains: tuple[float, ...],
    ) -> bool:
        """Make the old default curve flat; True when it was still the untouched default.

        A chosen preset counts as a choice, even when it has the old default gains.
        """
        try:
            has_chosen_preset = bool(params.get(SettingsJsonKeys.ACTIVE_PRESET_LEGACY)) or any(
                isinstance(entry, dict)
                and entry.get(SettingsJsonKeys.PARAMS) is params
                and entry.get(SettingsJsonKeys.ACTIVE_PRESET)
                for entry in raw_nodes.values()
            )
            gains = params.get(EqParamKeys.GAINS)
            if has_chosen_preset or not isinstance(gains, list) or len(gains) != len(legacy_gains):
                return False
            if not all(
                SettingsUpgradeHelper.s_ParamMatches(value, legacy)
                for value, legacy in zip(gains, legacy_gains, strict=True)
            ):
                return False
            params[EqParamKeys.GAINS] = [0.0] * len(gains)
            params[EqParamKeys.CURVE_TYPE] = CurveType.PCHIP.value
            return True
        except Exception as exc:
            raise RuntimeError("Failed to flatten the old equalizer curve") from exc
        finally:
            pass

    @staticmethod
    def c_SpreadFrequencies(saved: object) -> list[object] | None:
        """Return saved bands at least the node's minimum apart; None when they need no change."""
        try:
            if not isinstance(saved, list) or len(saved) < 2:
                return None
            if any(JsonNumber.s_Float(band) is None for band in saved):
                return None
            bands = [float(band) for band in saved]
            gap = SettingsSchemaConstants.EQ_MIN_BAND_GAP_HZ
            digits = SettingsSchemaConstants.EQ_BAND_DIGITS
            floor_hz = EqConstants.MIN_FREQUENCY_HZ
            if all(high - low >= gap for low, high in pairwise(bands)) and bands[0] >= floor_hz:
                return None
            bands[0] = round(max(bands[0], floor_hz), digits)
            for band_index in range(1, len(bands)):
                lowest = bands[band_index - 1] + gap
                bands[band_index] = round(max(bands[band_index], lowest), digits)
            ceiling = SettingsSchemaConstants.EQ_MAX_BAND_HZ
            for band_index in reversed(range(len(bands))):
                bands[band_index] = round(min(bands[band_index], ceiling), digits)
                ceiling = bands[band_index] - gap
            if bands[0] < floor_hz:
                return None
            return list(bands)
        except Exception as exc:
            raise RuntimeError("Failed to spread the equalizer bands") from exc
        finally:
            pass

    @staticmethod
    def c_AddSlopeLists(params: dict[str, object], band_count: int) -> bool:
        """Give a curve without slopes one automatic slope per band; saved slopes stay."""
        try:
            params.setdefault(EqParamKeys.SLOPES, [0.0] * band_count)
            params.setdefault(EqParamKeys.SLOPE_MANUAL, [0] * band_count)
            return True
        except Exception as exc:
            raise RuntimeError("Failed to add the slope lists") from exc
        finally:
            pass
