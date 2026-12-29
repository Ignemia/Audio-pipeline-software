"""A node parameter that names something on this computer never travels in a settings file."""

from src.config import (
    DefaultSettingsFactory,
    ImportAction,
    ImportReportJsonKeys,
    SettingsExportService,
    SettingsImportConstants,
    SettingsJsonKeys,
    UserSettingsDocument,
)
from src.dsp_core import NodeIds
from src.dsp_nodes.io_common import IoNodeParamKeys
from tests.support.loader_probe import LoaderProbe

NODE = NodeIds.INPUT
KEY = IoNodeParamKeys.DEV
OWN_DEVICE = "my-microphone"


class TestNodeLocalParams:
    """The input device stands for every parameter of this kind."""

    @staticmethod
    def c_WithOwnDevice() -> UserSettingsDocument:
        """The settings of a user who chose a device."""
        try:
            document = DefaultSettingsFactory.s_CreateDefaultDocument()
            nodes = document.m_get_nodes()
            nodes[NODE] = nodes[NODE].m_with_updates(params={KEY: OWN_DEVICE})
            return document.m_with_updates(nodes=nodes)
        except Exception:
            raise
        finally:
            pass

    def test_it_is_not_exported(self) -> None:
        """The other parameters of the node still are."""
        try:
            own = self.c_WithOwnDevice()
            nodes = own.m_get_nodes()
            nodes[NODE] = nodes[NODE].m_with_updates(params={KEY: OWN_DEVICE, "trim": 1.0})
            own = own.m_with_updates(nodes=nodes)
            exported = SettingsExportService().m_build_export_document(own)
            document = exported.m_get_data()
            assert document is not None
            nodes_out = document[SettingsJsonKeys.NODES]
            assert isinstance(nodes_out, dict)
            params = nodes_out[NODE][SettingsJsonKeys.PARAMS]
            assert KEY not in params and "trim" in params
        except Exception:
            raise
        finally:
            pass

    def test_an_import_skips_it_and_says_so(self) -> None:
        """This computer keeps its own; the rest of the node is taken over."""
        try:
            params = {KEY: "somebody-else", IoNodeParamKeys.TRIM: 3.0}
            payload = {SettingsJsonKeys.NODES: {NODE: {SettingsJsonKeys.PARAMS: params}}}
            probe = LoaderProbe(self.c_WithOwnDevice(), payload)
            merged = probe.m_get_params(NODE)
            assert merged[KEY] == OWN_DEVICE and merged[IoNodeParamKeys.TRIM] == 3.0
            skipped = probe.m_get_actions(ImportAction.SKIPPED)
            assert [entry[ImportReportJsonKeys.REASON] for entry in skipped] == [
                SettingsImportConstants.MSG_SKIPPED_LOCAL_PARAM
            ]
        except Exception:
            raise
        finally:
            pass
