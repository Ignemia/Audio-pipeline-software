"""Builds the additive 'vad' block of GET /api/health from the speech gate nodes."""

from collections.abc import Callable

from src.dsp_core import IVoiceActivitySource, VadStatusKeys
from src.dsp_inference import InferenceConstants, ModelAssetCatalog, ModelAssetLocator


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
            self.__m_locator: ModelAssetLocator = ModelAssetLocator()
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
                "model_present": self.__m_silero_present(),
            }
        except Exception:
            return {"nodes": [], "any_fault": False, "model_present": False}
        finally:
            pass

    def __m_silero_present(self) -> bool:
        """Return True when the Silero file passes its pinned hash."""
        try:
            spec = ModelAssetCatalog.s_Get(InferenceConstants.ID_SILERO).m_get_data()
            return (
                spec is not None
                and self.__m_locator.m_resolve(spec, self.__m_model_path).m_is_ok()
            )
        except Exception:
            return False
        finally:
            pass
