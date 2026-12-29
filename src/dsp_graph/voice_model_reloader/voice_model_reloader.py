"""Loads speech detectors off the DSP thread and swaps them in on it."""

from src.dsp_core import (
    IPreparedVoiceDetector,
    IVoiceActivitySource,
    IVoiceModelHost,
    ServiceResult,
    StatusCode,
)
from src.dsp_graph.audio_graph_service import AudioGraphService
from src.dsp_graph.audition_shadow_pool import AuditionShadowPool
from src.dsp_graph.voice_model_reloader.constants import (
    MSG_FALLBACK,
    MSG_LOADED,
    MSG_RELOAD_FAILED,
    MSG_UNUSED,
)


class VoiceModelReloader:
    """Knows the speech sources of the graph and of the solo clones."""

    def __init__(self, graph_service: AudioGraphService, shadow_pool: AuditionShadowPool) -> None:
        """Bind the graph and the clones whose detectors are loaded."""
        try:
            self.__m_graph: AudioGraphService = graph_service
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

    def m_prepare(self, backend: str) -> list[tuple[IVoiceModelHost, IPreparedVoiceDetector]]:
        """Off the DSP thread: load a detector for every source configured for backend.

        Cached solo clones are included, so solo and output use the same detector (KD-034).
        """
        try:
            prepared: list[tuple[IVoiceModelHost, IPreparedVoiceDetector]] = []
            for node in [*self.m_get_sources(), *self.__m_shadow_pool.m_get_nodes()]:
                if not isinstance(node, IVoiceModelHost):
                    continue
                detector = node.m_prepare_vad_model(backend)
                if detector is not None:
                    prepared.append((node, detector))
            return prepared
        except Exception:
            return []
        finally:
            pass

    def m_reload(
        self, prepared: list[tuple[IVoiceModelHost, IPreparedVoiceDetector]]
    ) -> ServiceResult[bool]:
        """DSP thread: install prepared detectors; ERROR when none or a graph node's did not load.

        A clone does not count: if its settings changed meanwhile, its next sync rebuilds it.
        """
        try:
            results: list[bool] = []
            for host, detector in prepared:
                loaded = host.m_reload_vad_model(detector)
                if isinstance(host, IVoiceActivitySource) and host.m_is_vad_broadcast_enabled():
                    results.append(loaded)
            if not results:
                return ServiceResult.s_Err(
                    MSG_UNUSED, StatusCode.NO_DATA, data=False
                )
            if all(results):
                return ServiceResult.s_Ok(True, MSG_LOADED)
            return ServiceResult.s_Err(
                MSG_FALLBACK, StatusCode.ERROR, False
            )
        except Exception as exc:
            failure = MSG_RELOAD_FAILED.format(reason=exc)
            return ServiceResult.s_Err(failure, StatusCode.ERROR, data=False)
        finally:
            pass
