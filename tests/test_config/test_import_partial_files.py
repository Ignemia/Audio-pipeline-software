"""A file that names only a few settings changes those, and the report tells the truth."""

import pytest

from src.config import DefaultSettingsFactory, ImportAction, UserSettingsDocument
from src.dsp_core import NodeIds
from src.dsp_nodes.denoise import DenoiseParamKeys
from tests.support.loader_probe import LoaderProbe


class TestImportPartialFiles:
    """What a partial file does to the settings the user already has."""

    @staticmethod
    def c_Settings(node_id: str, params: dict[str, object]) -> UserSettingsDocument:
        """Return the default settings with these values on one node."""
        try:
            document = DefaultSettingsFactory.s_CreateDefaultDocument()
            nodes = document.m_get_nodes()
            nodes[node_id] = nodes[node_id].m_with_updates(params=params)
            return document.m_with_updates(nodes=nodes)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("device", "expected", "action"),
        [
            ("my graphics card", "cpu", ImportAction.REJECTED),
            ("", "cpu", ImportAction.REJECTED),
            (" auto ", "auto", ImportAction.APPLIED),
        ],
    )
    def test_only_a_known_denoise_device_replaces_the_current_one(
        self, device: str, expected: str, action: ImportAction
    ) -> None:
        """The node refuses any other name, which would clear the choice of the user."""
        try:
            probe = LoaderProbe(
                self.c_Settings(NodeIds.DENOISE, {DenoiseParamKeys.DEVICE: "cpu"}),
                {"nodes": {"denoise": {"params": {"device": device}}}},
            )
            assert probe.m_get_params(NodeIds.DENOISE)[DenoiseParamKeys.DEVICE] == expected
            assert probe.m_get_count(action) == 1
        except Exception:
            raise
        finally:
            pass
