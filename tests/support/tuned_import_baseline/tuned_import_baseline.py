"""The settings that the import loader tests import their files into."""

from src.config import DefaultSettingsFactory, UserSettingsDocument
from src.dsp_core import NodeIds
from tests.support.import_loader_constants import ImportLoaderConstants
from tests.support.loader_probe import LoaderProbe


class TunedImportBaseline:
    """Default settings with a changed compressor threshold, which an import must keep."""

    @staticmethod
    def s_CreateDocument() -> UserSettingsDocument:
        """Return the default settings with the tuned compressor threshold."""
        try:
            defaults = DefaultSettingsFactory.s_CreateDefaultDocument()
            nodes = defaults.m_get_nodes()
            tuned_comp = nodes[NodeIds.COMP].m_with_updates(
                params={"thresh": ImportLoaderConstants.TUNED_COMP_THRESH}
            )
            return defaults.m_with_updates(nodes={**nodes, NodeIds.COMP: tuned_comp})
        except Exception:
            raise
        finally:
            pass

    @classmethod
    def s_Merge(cls, payload: object) -> LoaderProbe:
        """Import the payload into these settings and return the probe with the result."""
        try:
            return LoaderProbe(cls.s_CreateDocument(), payload)
        except Exception:
            raise
        finally:
            pass
