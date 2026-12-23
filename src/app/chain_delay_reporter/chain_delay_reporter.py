"""How long the nodes in use hold the voice back, as the saved settings describe them."""

from src.config import PipelineStateStoreService
from src.dsp_core import DspBaseConstants, ILatencyReportingNode
from src.dsp_graph import AudioGraphService


class ChainDelayReporter:
    """Counts the enabled nodes of the active chain; sound devices are not included."""

    def __init__(self, graph: AudioGraphService, state_store: PipelineStateStoreService) -> None:
        """Read the live nodes through graph and the active chain from state_store."""
        try:
            self.__m_graph: AudioGraphService = graph
            self.__m_store: PipelineStateStoreService = state_store
        except Exception as exc:
            raise RuntimeError("Failed to initialize ChainDelayReporter") from exc
        finally:
            pass

    def m_get_delay_ms(self) -> float:
        """Return the delay in ms, rounded to one decimal."""
        try:
            document = self.__m_store.m_get_document_snapshot()
            samples = 0
            for node_id in document.m_get_active_nodes():
                node = self.__m_graph.m_get_node(node_id).m_get_data()
                if isinstance(node, ILatencyReportingNode) and node.m_is_enabled():
                    samples += int(node.m_get_latency_samples())
            rate = document.m_get_global_settings().m_sample_rate
            return round(samples * 1000.0 / (rate or DspBaseConstants.DEFAULT_SAMPLE_RATE), 1)
        except Exception:
            return 0.0
        finally:
            pass
