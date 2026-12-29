"""Loads speech detectors off the DSP thread and swaps them in on it."""

from src.dsp_core import (
    AudioNode,
    DspLog,
    IVoiceActivitySource,
    IVoiceModelHost,
    ServiceResult,
    StatusCode,
)
from src.dsp_graph.audition_shadow_pool import AuditionShadowPool
from src.dsp_graph.i_node_graph_view import INodeGraphView
from src.dsp_graph.prepared_voice_model import PreparedVoiceModel
from src.dsp_graph.voice_model_reloader.constants import (
    MSG_LOADED,
    MSG_PREPARE_FAILED,
    MSG_RELOAD_FAILED,
    MSG_UNUSED,
)


class VoiceModelReloader:
    """Knows the speech sources of the graph and of the solo clones."""

    def __init__(self, graph_service: INodeGraphView, shadow_pool: AuditionShadowPool) -> None:
        """Bind the graph and the clones whose detectors are loaded."""
        try:
            self.__m_graph: INodeGraphView = graph_service
            self.__m_shadow_pool: AuditionShadowPool = shadow_pool
        except Exception as exc:
            raise RuntimeError("Failed to initialize VoiceModelReloader") from exc
        finally:
            pass

    def m_get_sources(self) -> list[IVoiceActivitySource]:
        """Return the graph's broadcasting speech sources (audition shadow clones excluded)."""
        try:
            return [
                node
                for node in self.__m_graph.m_get_all_nodes()
                if isinstance(node, IVoiceActivitySource) and node.m_is_vad_broadcast_enabled()
            ]
        except Exception:
            return []
        finally:
            pass

    def m_prepare(self, backend: str) -> list[PreparedVoiceModel]:
        """Off the DSP thread: load a detector for every source configured for backend.

        Cached solo clones are included, so solo and output use the same detector (KD-034).
        A node that fails is logged and listed without a detector, so m_reload reports it.
        """
        try:
            prepared: list[PreparedVoiceModel] = []
            for node in [*self.m_get_sources(), *self.__m_shadow_pool.m_get_nodes()]:
                if not isinstance(node, IVoiceModelHost):
                    continue
                try:
                    detector = node.m_prepare_vad_model(backend)
                except Exception as exc:
                    node_id = node.m_get_node_id() if isinstance(node, AudioNode) else ""
                    DspLog.s_Error(MSG_PREPARE_FAILED, node_id, exc=exc)
                    prepared.append(PreparedVoiceModel(node, None))
                    continue
                if detector is not None:
                    prepared.append(PreparedVoiceModel(node, detector))
            return prepared
        except Exception as exc:  # an empty list would read as "no speech gate uses it"
            raise RuntimeError(MSG_PREPARE_FAILED) from exc
        finally:
            pass

    def m_reload(self, prepared: list[PreparedVoiceModel]) -> ServiceResult[bool]:
        """DSP thread: install prepared detectors; ERROR when none or a graph node's did not load.

        A clone does not count: if its settings changed meanwhile, its next sync rebuilds it.
        """
        try:
            results: list[ServiceResult[bool]] = []
            for model in prepared:
                host = model.m_host
                loaded = host.m_reload_vad_model(model.m_detector)
                if isinstance(host, IVoiceActivitySource) and host.m_is_vad_broadcast_enabled():
                    results.append(loaded)
            if not results:
                return ServiceResult.s_Err(
                    MSG_UNUSED, StatusCode.NO_DATA, data=False
                )
            for loaded in results:
                if loaded.m_is_err():
                    return ServiceResult.s_Err(loaded.m_get_message(), StatusCode.ERROR, False)
            return ServiceResult.s_Ok(True, MSG_LOADED)
        except Exception as exc:
            failure = MSG_RELOAD_FAILED.format(reason=exc)
            return ServiceResult.s_Err(failure, StatusCode.ERROR, data=False)
        finally:
            pass
