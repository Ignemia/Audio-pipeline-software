"""An export is the user's own backup: it brings a completely changed setup back."""

import json
from copy import deepcopy
from typing import Any

from src.config import (
    DefaultSettingsFactory,
    ImportAction,
    SettingsDocumentReader,
    SettingsExportConstants,
    SettingsExportService,
    SettingsJsonKeys,
)
from tests.support.changed_setup import ChangedSetup
from tests.support.loader_probe import LoaderProbe


class TestWholeSetupTransfer:
    """Every value differs from the default one, so none that is left out goes unnoticed."""

    @staticmethod
    def c_WithDevicesOf(changed: dict[str, Any], other: dict[str, Any]) -> dict[str, Any]:
        """Return the changed settings with the devices, which never travel, of the other ones."""
        try:
            expected = deepcopy(changed)
            for key in SettingsExportConstants.LOCAL_GLOBAL_FIELDS & set(other["global"]):
                expected["global"][key] = other["global"][key]
            for node_id, keys in SettingsExportConstants.LOCAL_PARAMS.items():
                for key in keys:
                    expected["nodes"][node_id]["params"][key] = other["nodes"][node_id]["params"][
                        key
                    ]
            return expected
        except Exception:
            raise
        finally:
            pass

    def test_nothing_of_the_changed_setup_equals_the_defaults(self) -> None:
        """A value that is the default one anyway would prove nothing below."""
        try:
            changed = ChangedSetup.s_Document()
            defaults: Any = DefaultSettingsFactory.s_CreateDefaultDocument().m_to_dict()
            pairs = [("global", changed["global"], defaults["global"])]
            places = [one["layout"]["node_positions"] for one in (changed, defaults)]
            pairs.append(("positions", *places))
            for node_id, node in changed["nodes"].items():
                usual = defaults["nodes"][node_id]
                pairs += [(node_id, node, usual), (node_id, node["params"], usual["params"])]
            unchanged = [
                f"{name}.{key}"
                for name, values, usual in pairs
                for key in usual
                if values[key] == usual[key]
            ]
            assert unchanged == [f"global.{key}" for key in ChangedSetup.ONE_VALUE_ONLY]
            for key in ("graph", "eq_presets", "ui"):
                assert changed[key] != defaults[key]
        except Exception:
            raise
        finally:
            pass

    def test_export_and_import_bring_the_whole_setup_back(self) -> None:
        """The setup of one computer arrives on a new one, but for its sound devices."""
        try:
            saved = ChangedSetup.s_Document()
            document = SettingsDocumentReader.s_ReadComplete(deepcopy(saved)).m_get_data()
            assert document is not None
            exported = SettingsExportService().m_build_export_document(document).m_get_data()
            new_computer = DefaultSettingsFactory.s_CreateDefaultDocument()
            before: Any = new_computer.m_to_dict()
            probe = LoaderProbe(new_computer, json.loads(json.dumps(exported)))
            merged = probe.m_get_document()
            assert merged is not None
            for action in (ImportAction.CLAMPED, ImportAction.REJECTED):
                assert probe.m_get_paths(action) == []
            assert sorted(probe.m_get_paths(ImportAction.SKIPPED)) == [  # it describes the file
                SettingsExportConstants.DOCUMENT_KIND,
                SettingsExportConstants.EXPORTED_AT_ISO,
                SettingsExportConstants.SECTIONS,
            ]
            restored: Any = merged.m_to_dict()
            expected = self.c_WithDevicesOf(saved, before)
            for section in ("global", "nodes", "layout", "eq_presets"):
                assert restored[section] == expected[section]
            for key in (SettingsJsonKeys.ACTIVE_NODES, SettingsJsonKeys.EDGES):
                assert restored["graph"][key] == expected["graph"][key]
            # what an export leaves out stays as it is on the new computer
            assert restored["ui"] == before["ui"]
            assert restored["graph"]["audition"] == before["graph"]["audition"]
        except Exception:
            raise
        finally:
            pass
