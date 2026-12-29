"""Builds the additive 'vad' block of GET /api/health from the speech gate nodes."""

from collections.abc import Callable

from src.api.api_response_keys import ApiResponseKeys
from src.dsp_core import IVoiceActivitySource, VadStatusKeys
from src.dsp_inference import ModelAssetCatalog, ModelAssetId, ModelAssetLocator


class VadHealthReporter:
    """Aggregates backend, model_loaded and vad_fault of every primary speech gate node."""

    HEALTH_NODE_KEYS: tuple[str, ...] = (
        VadStatusKeys.NODE_ID,
        VadStatusKeys.BACKEND,
        VadStatusKeys.MODEL_LOADED,
        VadStatusKeys.VAD_FAULT,
    )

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
        """Return nodes, any_fault and model_present (verified against the pinned SHA-256).

        A detector that cannot be read is a fault, so /api/health still answers.
        """
        try:
            nodes: list[dict[str, object]] = []
            for source in self.__m_provider():
                status = source.m_get_vad_status().m_to_dict()
                nodes.append({key: status.get(key) for key in self.HEALTH_NODE_KEYS})
            return {
                ApiResponseKeys.NODES: nodes,
                ApiResponseKeys.ANY_FAULT: any(
                    bool(node[VadStatusKeys.VAD_FAULT]) for node in nodes
                ),
                ApiResponseKeys.MODEL_PRESENT: self.__m_silero_present(),
            }
        except Exception:
            return {
                ApiResponseKeys.NODES: [],
                ApiResponseKeys.ANY_FAULT: True,
                ApiResponseKeys.MODEL_PRESENT: False,
            }
        finally:
            pass

    def __m_silero_present(self) -> bool:
        """Return True when the Silero file passes its pinned hash."""
        try:
            spec = ModelAssetCatalog.s_Get(ModelAssetId.SILERO.value).m_get_data()
            return (
                spec is not None
                and self.__m_locator.m_resolve(spec, self.__m_model_path).m_is_ok()
            )
        except Exception:
            return False
        finally:
            pass
