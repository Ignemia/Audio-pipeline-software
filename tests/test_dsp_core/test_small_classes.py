"""Direct checks for small data/constant classes introduced by the refactor."""

from src.audio.loopback import WasapiLoopbackConstants
from src.audio.loopback_target_resolver import LoopbackTarget
from src.dsp_core import NodeImplementationStatus, NodeMeta, NodeRegistryConstants
from src.dsp_nodes.catalog_entry import CatalogEntry
from src.dsp_nodes.default_node_catalog import DefaultNodeCatalog
from src.dsp_nodes.io_common import IoNodeConstants, IoPresetCatalog
from src.dsp_nodes.mic_input import MicInputNode
from src.dsp_nodes.passthrough import PassthroughAudioNode, PassthroughConstants
from src.dsp_nodes.virtual_output import VirtualOutputNode


class SmallClassConstants:
    """Expected values."""

    RATE: int = 48000
    DEVICE: str = "speakers"


class TestSmallClasses:
    """Value holders keep their contract."""

    def test_loopback_target_fields(self) -> None:
        target = LoopbackTarget(SmallClassConstants.DEVICE, True)
        assert target.device == SmallClassConstants.DEVICE and target.should_run is True
        assert WasapiLoopbackConstants.DEFAULT_ENDPOINT_ID == "default"

    def test_catalog_entry_and_meta_defaults(self) -> None:
        entry = DefaultNodeCatalog.s_Entries()[0]
        assert isinstance(entry, CatalogEntry) and isinstance(entry.m_meta, NodeMeta)
        meta = NodeMeta("x", "X", NodeImplementationStatus.PASSTHROUGH_STUB)
        assert (
            meta.m_default_order is None and meta.m_optional is False and meta.m_param_keys is None
        )

    def test_registry_messages_are_distinct(self) -> None:
        messages = {
            NodeRegistryConstants.MSG_REGISTERED,
            NodeRegistryConstants.MSG_DUPLICATE,
            NodeRegistryConstants.MSG_UNKNOWN,
            NodeRegistryConstants.MSG_CREATE_FAILED,
        }
        assert len(messages) == 4

    def test_io_presets_are_accepted_by_their_nodes(self) -> None:
        mic = MicInputNode(sample_rate=SmallClassConstants.RATE)
        out = VirtualOutputNode(sample_rate=SmallClassConstants.RATE)
        for params in IoPresetCatalog.INPUT_PRESETS.values():
            assert all(mic.m_set_parameter(k, v).m_is_ok() for k, v in params.items())
        for params in IoPresetCatalog.OUTPUT_PRESETS.values():
            assert all(out.m_set_parameter(k, v).m_is_ok() for k, v in params.items())
        assert IoNodeConstants.MIN_GAIN_DB < 0.0 < IoNodeConstants.MAX_GAIN_DB

    def test_passthrough_param_names_and_ranges(self) -> None:
        node = PassthroughAudioNode("comp", "Comp", sample_rate=SmallClassConstants.RATE)
        assert node.m_set_parameter(
            PassthroughConstants.PARAM_GAIN_DB, PassthroughConstants.MAX_GAIN_DB
        ).m_is_ok()
        assert node.m_set_parameter(
            PassthroughConstants.PARAM_GAIN_DB, PassthroughConstants.MAX_GAIN_DB + 1.0
        ).m_is_err()
        assert node.m_set_parameter(PassthroughConstants.PARAM_PHASE_INVERT, "yes").m_is_err()
        assert node.m_set_parameter(PassthroughConstants.PARAM_OUTPUT_CAP_DB, 5.0).m_is_err()
