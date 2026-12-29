"""A settings file whose equalizer lists do not fit together (EQ-R5, EQ-R13)."""

import json
from pathlib import Path
from typing import Any

import pytest

from src.app.saved_settings_applier import SavedSettingsApplier
from src.config import (
    DefaultSettingsFactory,
    RuntimeEnvironmentMode,
    SettingsJsonKeys,
    StateStoreConstants,
    StorageConstants,
)
from src.dsp_nodes.eq import EqConstants
from tests.support.api_harness import ApiHarness

COPY_NAME = "settings.damaged-equalizer.json"
FLAT = [0.0] * EqConstants.DEFAULT_BANDS
BANDS = list(EqConstants.DEFAULT_FREQUENCIES)
SHORT_LISTS = {"gains": [6.0, 0.0, -6.0]}
CROWDED = {"frequencies": [31.25, 33.0, *BANDS[2:]], "gains": [6.0] * 10}
ONE_BAD_LIST = {
    "bandCount": 3,
    "frequencies": [100.0, 1000.0, 5000.0],
    "gains": [99.0, 0.0, 0.0],
    "slopes": [0.0] * 3,
    "slopeManual": [0] * 3,
}


class TestEqDamagedSettingsApi:
    """The equalizer starts flat, says so, and works again."""

    @staticmethod
    def c_WriteFile(folder: Path, changes: dict[str, Any]) -> str:
        """Save a settings file with these equalizer values and return its text."""
        try:
            raw: Any = DefaultSettingsFactory.s_CreateDefaultDocument().m_to_dict()
            equalizer = raw[SettingsJsonKeys.NODES]["eq"]
            equalizer[SettingsJsonKeys.PARAMS].update({**changes, "outGain": -2.0})
            equalizer[SettingsJsonKeys.ACTIVE_PRESET] = "radio:low"
            text = json.dumps(raw)
            folder.mkdir(parents=True)
            path = folder / StorageConstants.SETTINGS_FILENAME
            path.write_text(text, encoding="utf-8")
            return text
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_RepairAsAtStart(h: ApiHarness) -> list[str]:
        """Run the start step of the application; return the warnings it keeps."""
        try:
            store, hydrator = h.m_state_store, h.m_hydrator
            applied = SavedSettingsApplier(store, hydrator).m_apply()
            assert applied.m_is_ok() and applied.m_get_data(), applied.m_get_message()
            warnings: Any = store.m_get_sync_status().m_to_dict()["warnings"]
            return warnings
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("changes", [SHORT_LISTS, CROWDED, ONE_BAD_LIST])
    def test_equalizer_starts_flat_and_everything_works_again(
        self, tmp_path: Path, changes: dict[str, Any]
    ) -> None:
        """Sound, saved settings and page agree; updates, profiles and full saves are accepted."""
        try:
            config_dir = tmp_path / "config"
            before = self.c_WriteFile(config_dir, changes)
            h = ApiHarness(
                tmp_path / "config", tmp_path / "rec", RuntimeEnvironmentMode.FULL_WORKSTATION
            )
            try:
                warnings = self.c_RepairAsAtStart(h)
                assert any(StateStoreConstants.MSG_SAVED_CURVE_NOT_USED in w for w in warnings)
                assert (config_dir / COPY_NAME).read_text(encoding="utf-8") == before
                status: Any = h.m_state_store.m_get_sync_status().m_to_dict()
                assert StorageConstants.MSG_CURVE_KEPT.format(name=COPY_NAME) in status["warnings"]

                _, body = h.m_request_json("GET", "/api/settings")
                document = body["data"]["settings"]
                saved = document[SettingsJsonKeys.NODES]["eq"]
                assert saved[SettingsJsonKeys.ACTIVE_PRESET] is None
                # The start drops the damaged curve keys; a key that is not saved means flat.
                assert saved[SettingsJsonKeys.PARAMS].get("gains", FLAT) == FLAT
                assert saved[SettingsJsonKeys.PARAMS].get("frequencies", BANDS) == BANDS
                assert saved[SettingsJsonKeys.PARAMS]["outGain"] == -2.0
                _, node = h.m_request_json("GET", "/api/nodes/eq")
                assert node["data"]["params"]["gains"] == FLAT

                boosted = [3.0, *FLAT[1:]]
                code, node = h.m_request_json(
                    "PUT", "/api/nodes/eq", {"params": {"gains": boosted}}
                )
                assert code == 200, node
                assert max(node["data"]["response"]["response_db"]) > 0.5
                code, body = h.m_request_json(
                    "POST", "/api/profiles/apply", {"profile": "light_gaming", "earbuds": False}
                )
                assert code == 200, body
                _, body = h.m_request_json("GET", "/api/settings")
                code, body = h.m_request_json("PUT", "/api/settings", body["data"])
                assert code == 200, body
            finally:
                h.m_shutdown()
        except Exception:
            raise
        finally:
            pass

    def test_a_usable_equalizer_makes_no_copy_and_no_warning(self, tmp_path: Path) -> None:
        """A valid saved curve is applied as it is."""
        try:
            config_dir = tmp_path / "config"
            self.c_WriteFile(config_dir, {"gains": [6.0] * 10})
            h = ApiHarness(
                tmp_path / "config", tmp_path / "rec", RuntimeEnvironmentMode.FULL_WORKSTATION
            )
            try:
                store = h.m_state_store
                assert not (config_dir / COPY_NAME).exists()
                assert store.m_get_sync_status().m_to_dict()["warnings"] == []
                document = store.m_get_document_snapshot()
                assert h.m_hydrator.m_strip_invalid_params(document)[1] == 0
                _, node = h.m_request_json("GET", "/api/nodes/eq")
                assert node["data"]["params"]["gains"] == [6.0] * 10
            finally:
                h.m_shutdown()
        except Exception:
            raise
        finally:
            pass

    def test_corrupted_ten_band_frequencies_rejects_whole_curve(self, tmp_path: Path) -> None:
        """A damaged frequencies field on a 10-band curve rejects the whole curve."""
        try:
            config_dir = tmp_path / "config"
            self.c_WriteFile(
                config_dir,
                {"bandCount": 10, "frequencies": "corrupt", "gains": [6.0] * 10},
            )
            harness = ApiHarness(
                tmp_path / "config", tmp_path / "rec", RuntimeEnvironmentMode.FULL_WORKSTATION
            )
            try:
                _, node = harness.m_request_json("GET", "/api/nodes/eq")
                assert node["data"]["params"]["gains"] == [0.0] * 10
            finally:
                harness.m_shutdown()
        except Exception:
            raise
        finally:
            pass
