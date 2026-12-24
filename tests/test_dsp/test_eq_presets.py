"""M14 task 14-002: the built-in voice presets (curves, pitch ids, measured response)."""

import numpy as np
import pytest

from src.dsp_nodes.eq import EqPresetCatalog, VoicePitch
from tests.support.eq_preset_plan_table import EqPresetPlanTable as Plan
from tests.support.eq_probe import EqProbe

REFERENCES = tuple(Plan.ROWS)


class TestEqPresets:
    """The catalogue against the plan's table, and the eq node applying it."""

    def test_references_and_titles_are_the_contract_ones(self) -> None:
        """Ten presets in the listed order; pitches only where the plan offers them."""
        try:
            assert [preset.m_id for preset in EqPresetCatalog.s_List()] == [
                "flat", "radio", "clarity", "asmr", "balanced",
                "boost", "dynamic", "less_nasal", "extreme", "walkie",
            ]  # fmt: skip
            assert [preset.m_title for preset in EqPresetCatalog.s_List()] == [
                "Flat", "Radio Host", "Voice Clarity", "ASMR", "Balanced",
                "General Boost", "Dynamic Voice", "Less Nasal", "For Extreme Voices",
                "Walkie Talkie",
            ]  # fmt: skip
            assert sorted(EqPresetCatalog.s_References()) == sorted(REFERENCES)
            notes = {p.m_id: p.m_note for p in EqPresetCatalog.s_List() if p.m_note}
            assert notes == {
                "extreme": "For very high or very deep voices. Keeps them natural; "
                "does not change your pitch."
            }
            extreme = EqPresetCatalog.s_Find("extreme")
            assert extreme is not None
            assert set(extreme.m_curves) == {VoicePitch.LOW, VoicePitch.HIGH}
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("reference", REFERENCES)
    def test_applying_loads_the_fifteen_bands_and_keeps_output_gain(self, reference: str) -> None:
        """EP-R1: the plan's values land in the node; outGain and the locks stay."""
        try:
            node = EqProbe.c_Node()
            assert node.m_apply_parameter_batch({"outGain": 3.0, "lockVertical": True}).m_is_ok()
            assert node.m_apply_preset(reference).m_is_ok()
            params = node.m_parameters
            assert params["bandCount"] == 15
            assert params["frequencies"] == list(Plan.FREQUENCIES)
            assert params["gains"] == Plan.c_Gains(reference)
            assert params["slopes"] == [0.0] * 15 and params["slopeManual"] == [0] * 15
            assert params["curveType"] == "pchip"
            assert params["outGain"] == 3.0 and params["lockVertical"] is True
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("reference", REFERENCES)
    def test_measured_response_is_within_1_db_of_every_kept_point(self, reference: str) -> None:
        """EP-R7, measured from the impulse response of the node."""
        try:
            node = EqProbe.c_Node()
            assert node.m_apply_preset(reference).m_is_ok()
            freqs, measured = EqProbe.c_Response(node)
            gains = np.array(Plan.c_Gains(reference))
            kept = gains > Plan.CUT_DB
            heard = np.interp(np.array(Plan.FREQUENCIES, dtype=np.float64), freqs, measured)
            assert np.max(np.abs(heard[kept] - gains[kept])) <= 1.0
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("name", ["radio", "clarity", "asmr"])
    def test_an_id_without_pitch_means_general(self, name: str) -> None:
        """ "radio" and "radio:general" are the same curve."""
        try:
            assert EqPresetCatalog.s_GetPreset(name) == EqPresetCatalog.s_GetPreset(
                f"{name}:general"
            )
            assert EqPresetCatalog.s_GetPreset(name) != EqPresetCatalog.s_GetPreset(f"{name}:low")
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        "reference",
        [
            "close", "far", "broadcast", "bright", "warm", "", "radio:", "radio:mid",
            "extreme", "extreme:general", "flat:low", "own:p-1", "nope",
        ],  # fmt: skip
    )
    def test_unknown_references_change_nothing(self, reference: str) -> None:
        """Old ids and missing pitches are refused and the curve stays."""
        try:
            node = EqProbe.c_Node()
            assert node.m_apply_preset("boost").m_is_ok()
            before = dict(node.m_parameters)
            assert node.m_apply_preset(reference).m_is_err()
            assert dict(node.m_parameters) == before
        except Exception:
            raise
        finally:
            pass
