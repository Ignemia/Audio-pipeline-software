"""NEW-08: a new echo canceller starts at what its strength gives; saved ones sound as before."""

from typing import Any

import pytest

from src.config import DefaultSettingsFactory, SettingsDocumentReader, SettingsSchemaConstants
from src.dsp_core import NodeConfigMode, NodeIds
from src.dsp_nodes.aec import AecParamKeys, EchoCancellationNode

SET_BY_STRENGTH = (
    AecParamKeys.STEP_SIZE,
    AecParamKeys.DTD_SENSITIVITY,
    AecParamKeys.RES_DEPTH_DB,
)
FORMER = {
    AecParamKeys.STEP_SIZE: 0.7425,
    AecParamKeys.DTD_SENSITIVITY: 0.55,
    AecParamKeys.RES_DEPTH_DB: 18.0,
}


class TestEchoCancellerDefaults:
    """Three values follow the Basic strength; a file may leave them out."""

    @staticmethod
    def c_Read(entry: dict[str, Any]) -> dict[str, object]:
        """Return the echo canceller's values of a settings file with that entry."""
        try:
            read = SettingsDocumentReader.s_ReadComplete(
                {
                    "schema_version": SettingsSchemaConstants.CURRENT_SCHEMA_VERSION,
                    "nodes": {NodeIds.AEC: entry},
                }
            )
            document = read.m_get_data()
            assert document is not None, read.m_get_message()
            return document.m_get_nodes()[NodeIds.AEC].m_get_params()
        except Exception:
            raise
        finally:
            pass

    def test_a_new_node_has_the_values_of_its_strength(self) -> None:
        """Setting Basic mode or the default strength on it changes nothing."""
        try:
            new = EchoCancellationNode().m_get_all_parameters()
            node = EchoCancellationNode()
            assert node.m_apply_basic_macros()
            assert node.m_get_all_parameters() == new
            assert DefaultSettingsFactory.DEFAULT_NODE_PARAMS[NodeIds.AEC] == new
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("named", [{}, {AecParamKeys.STEP_SIZE: 0.3}])
    def test_a_saved_advanced_node_keeps_the_former_defaults(self, named: dict[str, Any]) -> None:
        """Values the file names win; the others are those it sounded with."""
        try:
            entry = {"mode": NodeConfigMode.ADVANCED.value, "params": named}
            params = self.c_Read(entry)
            assert {key: params[key] for key in SET_BY_STRENGTH} == {**FORMER, **named}
        except Exception:
            raise
        finally:
            pass

    def test_a_saved_basic_node_gets_the_values_of_its_strength(self) -> None:
        """As the live node derives them."""
        try:
            params = self.c_Read({"params": {AecParamKeys.TAIL_MS: 64.0}})
            new = EchoCancellationNode().m_get_all_parameters()
            assert params == {**new, AecParamKeys.TAIL_MS: 64.0}
        except Exception:
            raise
        finally:
            pass
