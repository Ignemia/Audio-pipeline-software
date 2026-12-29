"""What the game warning reads from the running app, and what its buttons change."""

from src.app.denoise_node_lookup import DenoiseNodeLookup
from src.config import (
    PipelineStateStoreService,
    SettingsDocumentEditor,
    SettingsJsonKeys,
    SettingsSaving,
)
from src.dsp_core import NodeIds
from src.dsp_graph import INodeGraphView
from src.dsp_inference import (
    InferenceDeviceKey,
    ModelAssetCatalog,
    ModelAssetId,
    ModelAssetLocator,
)
from src.dsp_nodes.denoise import DenoiseEngineId, DenoiseParamKeys


class GameWarningActions:
    """Reads the denoise node and the settings; the two buttons only save a setting."""

    def __init__(
        self,
        graph: INodeGraphView,
        state_store: PipelineStateStoreService,
        models: ModelAssetLocator | None = None,
    ) -> None:
        """models says whether the smaller model is installed (tests pass a stub)."""
        try:
            self.__m_store: PipelineStateStoreService = state_store
            self.__m_models: ModelAssetLocator = models or ModelAssetLocator()
            self.__m_nodes: DenoiseNodeLookup = DenoiseNodeLookup(graph)
        except Exception as exc:
            raise RuntimeError("Failed to initialize GameWarningActions") from exc
        finally:
            pass

    def m_is_demanding_beside_games(self) -> bool:
        """Return True while a demanding model shares the graphics card with games."""
        try:
            node = self.__m_nodes.m_get_fixed_model_node()
            if node is None or not node.m_is_on_game_card():
                return False
            return node.m_is_demanding()
        except Exception:
            return False
        finally:
            pass

    def m_is_warning_enabled(self) -> bool:
        """Return the global setting."""
        try:
            document = self.__m_store.m_get_document_snapshot()
            return document.m_get_global_settings().m_is_game_warning_enabled()
        except Exception:
            return False
        finally:
            pass

    def m_disable_warning(self) -> bool:
        """Store "Don't warn me again"."""
        try:
            changes: dict[str, object] = {SettingsJsonKeys.GAME_WARNING: False}
            return self.__m_store.m_update_document(
                lambda document: SettingsDocumentEditor.s_ChangeGlobal(document, changes),
                SettingsSaving.NOW_OR_NEXT,
            ).m_is_ok()
        except Exception:
            return False
        finally:
            pass

    def m_use_smaller_model(self) -> bool:
        """Save FastEnhancer-S, or the processor without it; the supervisor then restarts."""
        try:
            smaller = self.__m_smaller_choice()
            return self.__m_store.m_update_document(
                lambda document: SettingsDocumentEditor.s_ChangeNode(
                    document, NodeIds.DENOISE, params=smaller
                ),
                SettingsSaving.NOW_OR_NEXT,
            ).m_is_ok()
        except Exception:
            return False
        finally:
            pass

    def __m_smaller_choice(self) -> dict[str, object]:
        """Return the settings of FastEnhancer-S, or of the processor without that model."""
        try:
            spec = ModelAssetCatalog.s_Get(ModelAssetId.FASTENHANCER_S.value).m_get_data()
            if spec is not None and self.__m_models.m_resolve(spec).m_is_ok():
                return {DenoiseParamKeys.MODEL: DenoiseEngineId.FASTENHANCER_S.value}
            return {
                DenoiseParamKeys.MODEL: DenoiseEngineId.AUTO.value,
                DenoiseParamKeys.DEVICE: InferenceDeviceKey.CPU.value,
            }
        except Exception as exc:
            raise RuntimeError(f"No smaller model choice: {exc}") from exc
        finally:
            pass
