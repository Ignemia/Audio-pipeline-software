"""Old names of the gain of the input and output nodes in a settings file."""

import pytest

from src.config import NodeSettingsModel
from src.dsp_core import NodeIds


class TestLegacyGainNames:
    """A file with a second spelling loads with the value it had."""

    @pytest.mark.parametrize(
        ("node_id", "old_name", "name"),
        [
            (NodeIds.INPUT, "gain", "trim"),
            (NodeIds.INPUT, "gain_db", "trim"),
            (NodeIds.OUTPUT, "trim", "gain"),
            (NodeIds.OUTPUT, "gain_db", "gain"),
        ],
    )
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
