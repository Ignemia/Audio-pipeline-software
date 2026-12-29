"""The start keeps the settings file before it removes what the running app refuses."""

import json
from pathlib import Path
from typing import Any

import pytest

from src.app.saved_settings_applier import SavedSettingsApplier
from src.config import (
    DefaultSettingsFactory,
    RuntimeEnvironmentMode,
    SettingsJsonKeys,
    StorageConstants,
)
from src.dsp_core import NodeIds
from tests.support.api_harness import ApiHarness

COPY_NAME = f"settings.{StorageConstants.DAMAGED_SETTINGS_MARK}.json"
KEPT = StorageConstants.MSG_REFUSED_KEPT.format(name=COPY_NAME)


class TestStartRepairCopy:
    """One unusable value or wire no longer costs the user's own setup."""

    @staticmethod
    def c_WriteFile(folder: Path, damage: str) -> str:
        """Save a settings file with one thing that the app refuses and return its text."""
        try:
            raw: Any = DefaultSettingsFactory.s_CreateDefaultDocument().m_to_dict()
            if damage == "value":
                raw[SettingsJsonKeys.NODES][NodeIds.GATE][SettingsJsonKeys.PARAMS]["thresh"] = 9e9
            if damage == "wire":
                edges = raw[SettingsJsonKeys.GRAPH][SettingsJsonKeys.EDGES]
                edges.append({**edges[-1], "source_id": "no_such_node"})
            text = json.dumps(raw)
            folder.mkdir(parents=True)
            (folder / StorageConstants.SETTINGS_FILENAME).write_text(text, encoding="utf-8")
            return text
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("damage", ["value", "wire", "none"])
    def test_the_file_is_kept_once_and_named(self, tmp_path: Path, damage: str) -> None:
        """The copy is the file as it was, also after later saves; a good file gets none."""
        try:
            folder = tmp_path / "config"
            before = self.c_WriteFile(folder, damage)
            harness = ApiHarness(folder, tmp_path / "rec", RuntimeEnvironmentMode.FULL_WORKSTATION)
            try:
                store = harness.m_state_store
                for _ in range(2):
                    applied = SavedSettingsApplier(store, harness.m_hydrator).m_apply()
                    assert applied.m_is_ok(), applied.m_get_message()
                    assert store.m_flush_now().m_is_ok()
                warnings: Any = store.m_get_sync_status().m_to_dict()["warnings"]
                copies = [item.name for item in folder.glob("settings.damaged-*")]
                if damage == "none":
                    assert (copies, warnings) == ([], [])
                    return
                assert copies == [COPY_NAME]
                assert (folder / COPY_NAME).read_text(encoding="utf-8") == before
                assert KEPT in warnings
            finally:
                harness.m_shutdown()
        except Exception:
            raise
        finally:
            pass
