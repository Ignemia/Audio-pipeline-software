"""What the game warning reads from the running app, and what its buttons change."""

from src.app.application_launcher import ApplicationLauncher
from src.config import SettingsJsonKeys
from src.dsp_core import IFixedModelNode, NodeIds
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
        self, launcher: ApplicationLauncher, models: ModelAssetLocator | None = None
    ) -> None:
        """models says whether the smaller model is installed (tests pass a stub)."""
        try:
            self.__m_launcher: ApplicationLauncher = launcher
            self.__m_models: ModelAssetLocator = models or ModelAssetLocator()
        except Exception as exc:
            raise RuntimeError("Failed to initialize GameWarningActions") from exc
        finally:
            pass

    def m_get_engine_beside_games(self) -> DenoiseEngineId | None:
        """Return the model only while it shares the graphics card with games."""
        try:
            node = self.__m_launcher.m_get_graph().m_get_node(NodeIds.DENOISE).m_get_data()
            if not isinstance(node, IFixedModelNode) or not node.m_is_on_game_card():
                return None
            engine = node.m_get_engine_id()
            return engine if isinstance(engine, DenoiseEngineId) else None
        except Exception:
            return None
        finally:
            pass

    def m_is_warning_enabled(self) -> bool:
        """Return the global setting."""
        try:
            document = self.__m_launcher.m_get_state_store().m_get_document_snapshot()
            return document.m_get_global_settings().m_is_game_warning_enabled()
        except Exception:
            return False
        finally:
            pass

    def m_disable_warning(self) -> bool:
        """Store "Don't warn me again"."""
        try:
            store = self.__m_launcher.m_get_state_store()
            return store.m_update_global_settings({SettingsJsonKeys.GAME_WARNING: False}).m_is_ok()
        except Exception:
            return False
        finally:
            pass

    def m_use_smaller_model(self) -> bool:
        """Save FastEnhancer-S, or the processor without it; the supervisor then restarts."""
        try:
            store = self.__m_launcher.m_get_state_store()
            smaller = self.__m_smaller_choice()
            return store.m_update_node_settings(NodeIds.DENOISE, params=smaller).m_is_ok()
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
