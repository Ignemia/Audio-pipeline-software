"""Importing an equalizer curve: all of it is taken over, or none (EQ-R5, EQ-R13)."""

from pathlib import Path
from typing import Any

import pytest

from src.api import ApiRouteConstants
from src.config import (
    ImportAction,
    RuntimeEnvironmentMode,
    SettingsImportConstants,
    SettingsJsonKeys,
)
from src.dsp_core import NodeConfigMode
from src.dsp_nodes.eq import EqConstants
from tests.support.api_harness import ApiHarness

PRESET = "radio:low"
OTHER_PRESET = "walkie"
BANDS = list(EqConstants.DEFAULT_FREQUENCIES)
CURRENT: dict[str, Any] = {
    "bandCount": 10,
    "frequencies": BANDS,
    "gains": [6.0, 3.0, *[0.0] * 7, -6.0],
    "slopes": [0.0] * 10,
    "slopeManual": [0] * 10,
    "curveType": "bspline",
}
THREE_BANDS: dict[str, Any] = {
    "bandCount": 3,
    "frequencies": [100.0, 1000.0, 5000.0],
    "gains": [4.0, 0.0, -4.0],
    "slopes": [0.0] * 3,
    "slopeManual": [0] * 3,
    "curveType": "pchip",
}
INDEPENDENT = {"outGain": -2.0, "lockHorizontal": False, "lockVertical": True}
UNUSABLE: dict[str, dict[str, Any]] = {
    "only gains, of another length": {"gains": [1.0] * 7},
    "complete, but two bands too close": {
        **CURRENT,
        "frequencies": [31.25, 33.0, *BANDS[2:]],
        "gains": [1.0] * 10,
    },
    "one list is not a list": {**THREE_BANDS, "gains": "loud"},
    "one list holds a gain out of range": {**THREE_BANDS, "gains": [99.0, 0.0, 0.0]},
    "unknown curve type": {**THREE_BANDS, "curveType": "wavy"},
    "band count without its lists": {"bandCount": 7},
}


class TestEqCurveImportApi:
    """POST /api/settings/import keeps the current curve when the one in the file is unusable."""

    @staticmethod
    def c_Start(folder: Path) -> ApiHarness:
        """A running server with a curve and its preset loaded."""
        try:
            h = ApiHarness(
                folder / "config", folder / "rec", RuntimeEnvironmentMode.FULL_WORKSTATION
            )
            code, body = h.m_request_json(
                "PUT", "/api/nodes/eq", {"params": CURRENT, "active_preset": PRESET}
            )
            assert code == 200, body
            return h
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Import(
        h: ApiHarness, equalizer: dict[str, Any], version: int | None = None
    ) -> tuple[dict[str, str], Any]:
        """Import one equalizer entry; return action by key and the saved entry."""
        try:
            payload: dict[str, Any] = {SettingsJsonKeys.NODES: {"eq": equalizer}}
            if version is not None:
                payload[SettingsJsonKeys.SCHEMA_VERSION] = version
            code, body = h.m_request_json("POST", ApiRouteConstants.ROUTE_SETTINGS_IMPORT, payload)
            report = body["data"][SettingsImportConstants.REPORT]
            actions = {e["path"].split(".")[-1]: e["action"] for e in report["entries"]}
            for action in ImportAction:
                assert report["summary"][action.value] == list(actions.values()).count(action.value)
            assert all(e["reason"] for e in report["entries"])
            is_used = {ImportAction.APPLIED.value, ImportAction.CLAMPED.value} & set(
                actions.values()
            )
            assert code == (200 if is_used else 400), body  # nothing to take over: refused
            if is_used:
                assert body["data"]["hydration"]["warnings"] == []
            _, body = h.m_request_json("GET", ApiRouteConstants.ROUTE_SETTINGS)
            return actions, body["data"]["settings"][SettingsJsonKeys.NODES]["eq"]
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_CheckCurve(h: ApiHarness, saved: Any, curve: dict[str, Any]) -> bool:
        """The saved settings and the running equalizer hold this curve."""
        try:
            _, body = h.m_request_json("GET", "/api/nodes/eq")
            live = body["data"]["params"]
            for key, value in curve.items():
                assert saved[SettingsJsonKeys.PARAMS][key] == value, key
                assert live[key] == value, key
            return True
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("curve", UNUSABLE.values(), ids=UNUSABLE.keys())
    def test_an_unusable_curve_keeps_the_current_one_and_its_preset(
        self, tmp_path: Path, curve: dict[str, Any]
    ) -> None:
        """Every curve value is reported as rejected; the independent values still apply."""
        try:
            h = self.c_Start(tmp_path)
            try:
                actions, saved = self.c_Import(
                    h,
                    {
                        "mode": NodeConfigMode.ADVANCED.value,
                        "active_preset": OTHER_PRESET,
                        "params": {**curve, **INDEPENDENT},
                    },
                )
                self.c_CheckCurve(h, saved, {**CURRENT, **INDEPENDENT})
                assert saved[SettingsJsonKeys.ACTIVE_PRESET] == PRESET
                assert saved[SettingsJsonKeys.MODE] == NodeConfigMode.ADVANCED.value
                refused = {k for k, v in actions.items() if v == ImportAction.REJECTED.value}
                assert refused == {*curve, SettingsJsonKeys.ACTIVE_PRESET}
                applied = {k for k, v in actions.items() if v == ImportAction.APPLIED.value}
                assert applied == {*INDEPENDENT, SettingsJsonKeys.MODE}
            finally:
                h.m_shutdown()
        except Exception:
            raise
        finally:
            pass

    def test_a_usable_curve_with_another_band_count_replaces_the_current_one(
        self, tmp_path: Path
    ) -> None:
        """All lists of the file fit together, so curve and preset are taken over."""
        try:
            h = self.c_Start(tmp_path)
            try:
                entry = {"active_preset": OTHER_PRESET, "params": THREE_BANDS}
                actions, saved = self.c_Import(h, entry)
                assert set(actions.values()) == {ImportAction.APPLIED.value}
                self.c_CheckCurve(h, saved, THREE_BANDS)
                assert saved[SettingsJsonKeys.ACTIVE_PRESET] == OTHER_PRESET
            finally:
                h.m_shutdown()
        except Exception:
            raise
        finally:
            pass

    def test_a_list_that_fits_the_current_bands_is_taken_over(self, tmp_path: Path) -> None:
        """A file may hold only a part of the curve; the old preset name no longer fits it."""
        try:
            h = self.c_Start(tmp_path)
            try:
                gains = [2.0] * 10
                actions, saved = self.c_Import(h, {"params": {"gains": gains}})
                assert actions == {"gains": ImportAction.APPLIED.value}
                self.c_CheckCurve(h, saved, {**CURRENT, "gains": gains})
                assert saved[SettingsJsonKeys.ACTIVE_PRESET] is None
            finally:
                h.m_shutdown()
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("params", [CURRENT, INDEPENDENT], ids=["same curve", "no curve"])
    def test_a_file_that_leaves_the_curve_alone_keeps_the_preset(
        self, tmp_path: Path, params: dict[str, Any]
    ) -> None:
        """The preset name still belongs to the curve."""
        try:
            h = self.c_Start(tmp_path)
            try:
                actions, saved = self.c_Import(h, {"params": params})
                assert set(actions.values()) == {ImportAction.APPLIED.value}
                self.c_CheckCurve(h, saved, {**CURRENT, **params})
                assert saved[SettingsJsonKeys.ACTIVE_PRESET] == PRESET
            finally:
                h.m_shutdown()
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("extra", [{}, {"params": INDEPENDENT}], ids=["alone", "with gain"])
    def test_a_preset_name_without_its_curve_is_refused(
        self, tmp_path: Path, extra: dict[str, Any]
    ) -> None:
        """The name of another preset would be shown next to the current curve."""
        try:
            h = self.c_Start(tmp_path)
            try:
                actions, saved = self.c_Import(h, {"active_preset": OTHER_PRESET, **extra})
                assert actions[SettingsJsonKeys.ACTIVE_PRESET] == ImportAction.REJECTED.value
                self.c_CheckCurve(h, saved, {**CURRENT, **extra.get("params", {})})
                assert saved[SettingsJsonKeys.ACTIVE_PRESET] == PRESET
            finally:
                h.m_shutdown()
        except Exception:
            raise
        finally:
            pass

    def test_a_params_section_that_is_no_object_brings_no_preset(self, tmp_path: Path) -> None:
        """Without its curve the name of the preset would be wrong."""
        try:
            h = self.c_Start(tmp_path)
            try:
                _, saved = self.c_Import(h, {"active_preset": OTHER_PRESET, "params": "junk"})
                self.c_CheckCurve(h, saved, CURRENT)
                assert saved[SettingsJsonKeys.ACTIVE_PRESET] == PRESET
            finally:
                h.m_shutdown()
        except Exception:
            raise
        finally:
            pass

    def test_a_file_from_an_older_schema(self, tmp_path: Path) -> None:
        """The upgrade adds slopes and moves close bands apart; what still misfits is refused."""
        try:
            h = self.c_Start(tmp_path)
            try:
                actions, saved = self.c_Import(h, {"params": {"gains": [1.0] * 7}}, version=6)
                assert set(actions.values()) == {ImportAction.REJECTED.value}
                self.c_CheckCurve(h, saved, CURRENT)
                assert saved[SettingsJsonKeys.ACTIVE_PRESET] == PRESET

                old = {
                    "bandCount": 3,
                    "frequencies": [100.0, 101.0, 5000.0],
                    "gains": [4.0, 0.0, -4.0],
                }
                actions, saved = self.c_Import(h, {"params": old}, version=6)
                assert set(actions.values()) == {ImportAction.APPLIED.value}
                params = saved[SettingsJsonKeys.PARAMS]
                assert params["frequencies"][1] - params["frequencies"][0] >= 4.9
                self.c_CheckCurve(h, saved, {"gains": old["gains"], "slopes": [0.0] * 3})
            finally:
                h.m_shutdown()
        except Exception:
            raise
        finally:
            pass
