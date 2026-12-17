"""Builds the additive 'vad' block of GET /api/health from the speech gate nodes."""

from collections.abc import Callable

from src.dsp_core import IVoiceActivitySource, VadStatusKeys
from src.dsp_nodes.speech_gate import ModelAssetLocator


class VadHealthReporter:
    """Aggregates backend, model_loaded and vad_fault of every primary speech gate node."""

    def __init__(
        self,
        source_provider: Callable[[], list[IVoiceActivitySource]],
        model_path: str = "",
    ) -> None:
        """Bind the dynamic source provider and the model path ('' = assets/models default)."""
        try:
            self.__m_provider: Callable[[], list[IVoiceActivitySource]] = source_provider
            self.__m_model_path: str = model_path
        except Exception:
            raise
        finally:
            pass

    def m_get_vad_dict(self) -> dict[str, object]:
        """Return nodes, any_fault and model_present (verified against the pinned SHA-256)."""
        try:
            nodes: list[dict[str, object]] = []
            for source in self.__m_provider():
                status = source.m_get_vad_status()
                nodes.append({key: status.get(key) for key in VadStatusKeys.HEALTH_NODE_KEYS})
            return {
                "nodes": nodes,
                "any_fault": any(bool(node[VadStatusKeys.VAD_FAULT]) for node in nodes),
                "model_present": ModelAssetLocator().m_resolve(self.__m_model_path).m_is_ok(),
            }
        except Exception:
            return {"nodes": [], "any_fault": False, "model_present": False}
        finally:
            pass
