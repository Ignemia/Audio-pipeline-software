"""M14 T08: flat default and one-time flattening of the old default (EQ-R14, R15)."""

from typing import Any

import pytest

from src.config import (
    DefaultSettingsFactory,
    SettingsJsonKeys,
    SettingsSchemaConstants,
    SettingsSchemaMigrator,
    SettingsValueDomainResolver,
)
from src.dsp_core import NodeIds
from tests.support.eq_probe import EqProbe


class TestEqSettings:
    """Defaults and the schema upgrades of the equalizer."""

    @staticmethod
    def c_Document(gains: list[float]) -> dict[str, Any]:
        """A saved schema 4 document with these EQ gains."""
        try:
            doc: Any = DefaultSettingsFactory.s_CreateDefaultDocument().m_to_dict()
            doc[SettingsJsonKeys.SCHEMA_VERSION] = 4
            doc[SettingsJsonKeys.NODES]["eq"][SettingsJsonKeys.PARAMS] = {
                "bandCount": 10,
                "frequencies": [31, 63, 125, 250, 500, 1000, 2000, 4000, 8000, 16000],
                "gains": list(gains),
                "curveType": "bezier",
                "lockHorizontal": True,
                "lockVertical": False,
                "outGain": 0.0,
            }
            return doc
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Migrated(doc: dict[str, Any]) -> dict[str, Any]:
        """EQ parameters after migration."""
        try:
            res = SettingsSchemaMigrator.s_Migrate(doc)
            assert res.m_is_ok(), res.m_get_message()
            data: Any = res.m_get_data()
            version = data[SettingsJsonKeys.SCHEMA_VERSION]
            assert version == SettingsSchemaConstants.CURRENT_SCHEMA_VERSION
            return data[SettingsJsonKeys.NODES]["eq"][SettingsJsonKeys.PARAMS]
        except Exception:
            raise
        finally:
            pass

    def test_r14_default_is_flat(self) -> None:
        """EQ-R14 and R15: flat, 10 spec bands, monotone spline."""
        try:
            params: Any = DefaultSettingsFactory.s_CreateDefaultNodes()["eq"].m_get_params()
            assert params["gains"] == [0.0] * 10
            assert params["frequencies"] == list(EqProbe.BANDS_10)
            assert params["curveType"] == "pchip"
            assert params["slopes"] == [0.0] * 10 and params["slopeManual"] == [0] * 10
        except Exception:
            raise
        finally:
            pass

    def test_schema_version_is_9(self) -> None:
        """Versions 5 and 6 belong to M16; 8 adds the preset library; 9 spreads the card layout."""
        try:
            assert SettingsSchemaConstants.CURRENT_SCHEMA_VERSION == 9
        except Exception:
            raise
        finally:
            pass

    def test_r14_old_default_gains_are_flattened(self) -> None:
        """EQ-R14: the former default becomes flat."""
        try:
            params = self.c_Migrated(self.c_Document(list(EqProbe.OLD_DEFAULT_GAINS)))
            assert params["gains"] == [0.0] * 10
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("index", [0, 5, 9])
    def test_r14_edited_curves_are_kept(self, index: int) -> None:
        """EQ-R14: one different value means the user chose it."""
        try:
            gains = [float(g) for g in EqProbe.OLD_DEFAULT_GAINS]
            gains[index] += 1.0
            assert self.c_Migrated(self.c_Document(gains))["gains"] == gains
        except Exception:
            raise
        finally:
            pass

    def test_edited_curve_gains_the_handle_lists(self) -> None:
        """A migrated curve gets one slope and one manual flag per point."""
        try:
            params = self.c_Migrated(self.c_Document([1.0] * 10))
            assert params["slopes"] == [0.0] * 10
            assert params["slopeManual"] == [0] * 10
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("version", [5, 6])
    def test_denoiser_versions_also_upgrade(self, version: int) -> None:
        """Versions 5 and 6 (M16) still get the flat default."""
        try:
            doc = self.c_Document(list(EqProbe.OLD_DEFAULT_GAINS))
            doc[SettingsJsonKeys.SCHEMA_VERSION] = version
            assert self.c_Migrated(doc)["gains"] == [0.0] * 10
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("key", "bounds"), [("bandCount", (3, 32)), ("outGain", (-18.0, 18.0))]
    )
    def test_saved_values_have_the_spec_bounds(self, key: str, bounds: tuple) -> None:
        """EQ-R5: the settings loader knows the ranges."""
        try:
            domain = SettingsValueDomainResolver().m_resolve_node_field(NodeIds.EQ, key)
            assert domain is not None and domain.m_get_bounds() == bounds
        except Exception:
            raise
        finally:
            pass

    def test_r14_a_chosen_preset_is_not_flattened(self) -> None:
        """EQ-R14: picking the close-mic preset is a user choice, even with the old values."""
        try:
            doc = self.c_Document(list(EqProbe.OLD_DEFAULT_GAINS))
            doc[SettingsJsonKeys.NODES]["eq"][SettingsJsonKeys.ACTIVE_PRESET] = "close"
            assert self.c_Migrated(doc)["gains"] == [float(g) for g in EqProbe.OLD_DEFAULT_GAINS]
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        "saved",
        [
            [50, 54, 125, 250, 500, 1000, 2000, 4000, 8000, 16000],
            [20, 21, 22, 23, 24, 25, 26, 27, 28, 29],
            [31, 63, 125, 250, 500, 1000, 19990, 19995, 19998, 20000],
        ],
    )
    def test_close_bands_are_spread_so_the_node_accepts_them(self, saved: list[float]) -> None:
        """EQ-R13: the old editor allowed gaps under 4.9 Hz; the node refuses them."""
        try:
            doc = self.c_Document([6.0] * 10)
            doc[SettingsJsonKeys.NODES]["eq"][SettingsJsonKeys.PARAMS]["frequencies"] = saved
            params = self.c_Migrated(doc)
            assert EqProbe.c_Node().m_apply_parameter_batch(params).m_is_ok()
            moved = [abs(new - old) for new, old in zip(params["frequencies"], saved, strict=True)]
            assert max(moved) <= 4.92 * len(saved)
            assert params["gains"] == [6.0] * 10
        except Exception:
            raise
        finally:
            pass

    def test_well_spaced_bands_are_not_moved(self) -> None:
        """Migration leaves valid frequencies exactly as saved."""
        try:
            doc = self.c_Document([6.0] * 10)
            saved = list(doc[SettingsJsonKeys.NODES]["eq"][SettingsJsonKeys.PARAMS]["frequencies"])
            assert self.c_Migrated(doc)["frequencies"] == saved
        except Exception:
            raise
        finally:
            pass
