"""Applies the answer to "What do you mostly do?" as one change."""

from collections.abc import Callable
from typing import ClassVar

from src.config.canvas_layout_arranger import CanvasLayoutArranger
from src.config.enums import OverarchingPresetId, UsageProfile
from src.config.node_position2_d import NodePosition2D
from src.config.node_settings_model import NodeSettingsModel
from src.config.pipeline_state_store_service import PipelineStateStoreService
from src.config.settings_json_keys import SettingsJsonKeys
from src.config.settings_schema_constants import SettingsSchemaConstants
from src.config.usage_profile_catalog import UsageProfileCatalog
from src.config.user_settings_document import UserSettingsDocument
from src.dsp_core import NodeIds, ServiceResult, StatusCode
from src.dsp_graph import AuditionSelection, GraphConstants, GraphEdge
from src.dsp_nodes.aec import AecParamKeys
from src.dsp_nodes.denoise import DenoiseParamKeys


class UsageProfileService:
    """Applies the chosen usage profile to the settings as one change.

    Sound devices, the noise removal model and where it runs stay as the user set them.
    """

    KEPT: ClassVar[dict[str, tuple[str, ...]]] = {
        NodeIds.AEC: (AecParamKeys.REF_DEVICE,),
        NodeIds.DENOISE: (
            DenoiseParamKeys.MODEL,
            DenoiseParamKeys.DEVICE,
            DenoiseParamKeys.GPU_PRIORITY,
            DenoiseParamKeys.STABILITY_MS,
            DenoiseParamKeys.FAIL_POLICY,
        ),
    }

    def __init__(
        self,
        state_store: PipelineStateStoreService,
        apply: Callable[[UserSettingsDocument], ServiceResult[dict[str, object]]],
    ) -> None:
        """Keep the settings store and the step that applies a changed document.

        apply validates a whole document, makes it live and saves it; or changes nothing.
        """
        try:
            self.__m_store: PipelineStateStoreService = state_store
            self.__m_apply: Callable[
                [UserSettingsDocument], ServiceResult[dict[str, object]]
            ] = apply
        except Exception as exc:
            raise RuntimeError("Failed to initialize UsageProfileService") from exc
        finally:
            pass

    def m_build(
        self, profile: UsageProfile, has_earbuds: bool = False
    ) -> ServiceResult[UserSettingsDocument]:
        """Return the current settings with the chain of the profile."""
        try:
            nodes = UsageProfileCatalog.s_Get(profile)
            if not nodes:
                return ServiceResult.s_Err(
                    SettingsSchemaConstants.MSG_INVALID_PROFILE, StatusCode.INVALID_PARAMETER
                )
            if has_earbuds and UsageProfileCatalog.s_AsksForEarbuds(profile):
                nodes.pop(NodeIds.AEC, None)
            document = self.__m_store.m_get_document_snapshot()
            changed = document.m_get_global_settings().m_with_updates(
                {
                    SettingsJsonKeys.USAGE_PROFILE: profile.value,
                    SettingsJsonKeys.ACTIVE_OVERARCHING: OverarchingPresetId.CUSTOM.value,
                }
            )
            shared = changed.m_get_data()
            if changed.m_is_err() or shared is None:
                return ServiceResult.s_Err(changed.m_get_message(), changed.m_get_code())
            chain = [GraphConstants.INPUT_NODE_ID, *nodes, GraphConstants.OUTPUT_NODE_ID]
            places = {
                dom_id: NodePosition2D(spot[SettingsJsonKeys.X], spot[SettingsJsonKeys.Y])
                for dom_id, spot in CanvasLayoutArranger.s_Arrange(chain).items()
            }
            return ServiceResult.s_Ok(
                document.m_with_updates(
                    global_settings=shared,
                    nodes=UsageProfileService.c_SwitchOn(document.m_get_nodes(), nodes),
                    active_nodes=chain,
                    edges=GraphEdge.s_Chain(chain),
                    audition=AuditionSelection.s_FromNodeIds([GraphConstants.OUTPUT_NODE_ID]),
                    node_positions={**document.m_get_node_positions(), **places},
                )
            )
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR)
        finally:
            pass

    @staticmethod
    def c_SwitchOn(
        saved: dict[str, NodeSettingsModel], profile_nodes: dict[str, dict[str, object]]
    ) -> dict[str, NodeSettingsModel]:
        """Return saved with the profile's nodes on with its parameters, keeping the KEPT ones."""
        try:
            switched = dict(saved)
            for node_id, params in profile_nodes.items():
                before = saved.get(node_id, NodeSettingsModel(node_id))
                old_params = before.m_get_params()
                for key in UsageProfileService.KEPT.get(node_id, ()):
                    params[key] = old_params.get(key, params.get(key))
                switched[node_id] = NodeSettingsModel(
                    node_id=node_id,
                    enabled=True,
                    mode=before.m_get_mode(),
                    active_preset=None,
                    params=params,
                )
            return switched
        except Exception as exc:
            raise ValueError(f"Profile nodes failed: {exc}") from exc
        finally:
            pass

    def m_apply(
        self, profile: UsageProfile, has_earbuds: bool = False
    ) -> ServiceResult[dict[str, object]]:
        """Validate first; nothing changes on failure."""
        try:
            if profile == UsageProfile.SKIPPED:
                return self.m_skip()
            built = self.m_build(profile, has_earbuds)
            document = built.m_get_data()
            if built.m_is_err() or document is None:
                return ServiceResult.s_Err(built.m_get_message(), built.m_get_code())
            return self.__m_apply(document)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR)
        finally:
            pass

    def m_skip(self) -> ServiceResult[dict[str, object]]:
        """Remember that the question was answered with "keep my settings"."""
        try:
            saved = self.__m_store.m_update_global_settings(
                {SettingsJsonKeys.USAGE_PROFILE: UsageProfile.SKIPPED.value}
            )
            if saved.m_is_err():
                return ServiceResult.s_Err(saved.m_get_message(), saved.m_get_code())
            return ServiceResult.s_Ok({}, "")
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR)
        finally:
            pass

    def m_get_current(self) -> str:
        """Return the saved answer; an empty string means the question was never asked."""
        try:
            settings = self.__m_store.m_get_document_snapshot().m_get_global_settings()
            return settings.m_get_usage_profile().value
        except Exception:
            return UsageProfile.SKIPPED.value
        finally:
            pass
