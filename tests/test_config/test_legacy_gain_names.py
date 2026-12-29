"""Old names of the gain of the input and output nodes in a settings file."""

import pytest

from src.config import DefaultSettingsFactory, ImportAction, NodeSettingsModel
from src.dsp_core import NodeIds
from tests.support.loader_probe import LoaderProbe

OLD_NAMES = [
    (NodeIds.INPUT, "gain", "trim"),
    (NodeIds.INPUT, "gain_db", "trim"),
    (NodeIds.OUTPUT, "trim", "gain"),
    (NodeIds.OUTPUT, "gain_db", "gain"),
]


class TestLegacyGainNames:
    """A file with a second spelling loads with the value it had."""

    @pytest.mark.parametrize(("node_id", "old_name", "name"), OLD_NAMES)
    def test_an_old_name_is_read_as_the_present_one(
        self, node_id: str, old_name: str, name: str
    ) -> None:
        """The old name takes the place of the default and does not stay."""
        try:
            base = NodeSettingsModel(node_id=node_id, params={name: 0.0})
            parsed = NodeSettingsModel.s_FromDict(node_id, {"params": {old_name: 5.0}}, base=base)
            node = parsed.m_get_data()
            assert node is not None
            assert node.m_get_params() == {name: 5.0}
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(("node_id", "old_name", "name"), OLD_NAMES)
    def test_an_import_takes_the_value_of_an_old_name(
        self, node_id: str, old_name: str, name: str
    ) -> None:
        """The import reads the file as the start does; nothing is refused as unknown."""
        try:
            current = DefaultSettingsFactory.s_CreateDefaultDocument()
            probe = LoaderProbe(current, {"nodes": {node_id: {"params": {old_name: -5.0}}}})
            assert probe.m_get_params(node_id)[name] == -5.0
            assert old_name not in probe.m_get_params(node_id)
            assert not probe.m_get_paths(ImportAction.REJECTED)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("name", ["voice", None])
    def test_an_import_takes_a_preset_saved_among_the_parameters(self, name: str | None) -> None:
        """Old files keep the name there; it wins over the field, as at the start."""
        try:
            current = DefaultSettingsFactory.s_CreateDefaultDocument()
            entry = {"active_preset": "other", "params": {"_activePreset": name, "ratio": 4.0}}
            probe = LoaderProbe(current, {"nodes": {NodeIds.COMP: entry}})
            merged = probe.m_get_document()
            assert merged is not None
            assert merged.m_get_nodes()[NodeIds.COMP].m_get_active_preset() == name
            assert not probe.m_get_paths(ImportAction.REJECTED)
        except Exception:
            raise
        finally:
            pass
