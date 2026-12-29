"""Applies the answer to "What do you mostly do?" as one change."""

from collections.abc import Callable
from typing import ClassVar

from src.config.canvas_layout_arranger import CanvasLayoutArranger
from src.config.enums import OverarchingPresetId, UsageProfile
from src.config.i_settings_document_store import ISettingsDocumentStore
from src.config.node_position2_d import NodePosition2D
from src.config.node_settings_model import NodeSettingsModel
from src.config.settings_document_editor import SettingsDocumentEditor
from src.config.settings_json_keys import SettingsJsonKeys
from src.config.usage_profile_catalog import UsageProfileCatalog
from src.config.user_settings_document import UserSettingsDocument
from src.diagnostics import LoggedFailure, RuntimeEventCategory
from src.dsp_core import NodeConfigMode, NodeIds, ServiceResult
from src.dsp_graph import AuditionSelection, GraphConstants, GraphEdge
from src.dsp_nodes.aec import AecParamKeys
from src.dsp_nodes.denoise import DenoiseParamKeys
from src.dsp_nodes.io_common import IoNodeParamKeys
from src.dsp_nodes.speech_gate import SpeechGateParamKeys


class UsageProfileService:
    """Applies the chosen usage profile to the settings as one change.

    Sound devices, the speech detector, the noise removal model and where it runs stay as the
    user set them; an equalizer voice preset stays the one for the pitch of their voice.
    """

    KEPT: ClassVar[dict[str, tuple[str, ...]]] = {
        NodeIds.AEC: (AecParamKeys.REF_DEVICE,),
        NodeIds.SPEECH_GATE: (
            SpeechGateParamKeys.BACKEND,
            SpeechGateParamKeys.FAIL_POLICY,
        ),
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
        state_store: ISettingsDocumentStore,
        apply: Callable[
            [Callable[[], ServiceResult[UserSettingsDocument]]], ServiceResult[dict[str, object]]
        ],
    ) -> None:
        """Keep the settings store and the step that applies a changed document.

        apply runs the step that builds the document while no other change can come in, checks
        it, makes it live and saves it; or changes nothing.
        """
        try:
            self.__m_store: ISettingsDocumentStore = state_store
            self.__m_apply = apply
        except Exception as exc:
            raise RuntimeError("Failed to initialize UsageProfileService") from exc
        finally:
            pass

    def m_build(
        self, profile: UsageProfile, has_earbuds: bool = False
    ) -> ServiceResult[UserSettingsDocument]:
        """Return the current settings with the chain of the profile."""
        try:
            document = self.__m_store.m_get_document_snapshot()
            equalizer = document.m_get_nodes().get(NodeIds.EQ, NodeSettingsModel(NodeIds.EQ))
            pitch = UsageProfileCatalog.s_GetVoicePitch(equalizer.m_get_active_preset())
            chosen = UsageProfileCatalog.s_Get(profile, pitch)
            nodes = chosen.m_get_data()
            if chosen.m_is_err() or nodes is None:
                return chosen.m_as_error()
            if has_earbuds and UsageProfileCatalog.s_AsksForEarbuds(profile):
                nodes.pop(NodeIds.AEC, None)
            trim_db = UsageProfileCatalog.s_GetInputTrimDb(profile)
            changed = document.m_get_global_settings().m_with_updates(
                {
                    SettingsJsonKeys.USAGE_PROFILE: profile.value,
                    SettingsJsonKeys.ACTIVE_OVERARCHING: OverarchingPresetId.CUSTOM.value,
                }
            )
            shared = changed.m_get_data()
            if changed.m_is_err() or shared is None:
                return changed.m_as_error()
            chain = [GraphConstants.INPUT_NODE_ID, *nodes, GraphConstants.OUTPUT_NODE_ID]
            places = {
                dom_id: NodePosition2D(spot[SettingsJsonKeys.X], spot[SettingsJsonKeys.Y])
                for dom_id, spot in CanvasLayoutArranger.s_Arrange(chain).items()
            }
            return ServiceResult.s_Ok(
                document.m_with_updates(
                    global_settings=shared,
                    nodes=UsageProfileService.c_SwitchOn(
                        UsageProfileService.c_SetInputTrim(document.m_get_nodes(), trim_db), nodes
                    ),
                    active_nodes=chain,
                    edges=GraphEdge.s_Chain(chain),
                    audition=AuditionSelection.s_FromNodeIds([GraphConstants.OUTPUT_NODE_ID]),
                    node_positions={**document.m_get_node_positions(), **places},
                )
            )
        except Exception as exc:
            return LoggedFailure.s_Unexpected(exc, RuntimeEventCategory.SETTINGS)
        finally:
            pass

    @staticmethod
    def c_SetInputTrim(
        saved: dict[str, NodeSettingsModel], trim_db: float | None
    ) -> dict[str, NodeSettingsModel]:
        """Return saved with this microphone level; None and everything else change nothing."""
        try:
            if trim_db is None:
                return saved
            before = saved.get(NodeIds.INPUT, NodeSettingsModel(NodeIds.INPUT))
            return {
                **saved,
                NodeIds.INPUT: before.m_with_updates(params={IoNodeParamKeys.TRIM: trim_db}),
            }
        except Exception as exc:
            raise ValueError(f"Microphone level failed: {exc}") from exc
        finally:
            pass

    @staticmethod
    def c_SwitchOn(
        saved: dict[str, NodeSettingsModel], profile_nodes: dict[str, dict[str, object]]
    ) -> dict[str, NodeSettingsModel]:
        """Return saved with the profile's nodes on with its parameters, keeping the KEPT ones.

        They go to Basic mode: in Advanced, some nodes ignore values the profile sets.
        """
        try:
            switched = dict(saved)
            for node_id, values in profile_nodes.items():
                params = dict(values)
                preset = params.pop(SettingsJsonKeys.ACTIVE_PRESET, None)
                before = saved.get(node_id, NodeSettingsModel(node_id))
                old_params = before.m_get_params()
                for key in UsageProfileService.KEPT.get(node_id, ()):
                    if key in old_params:
                        params[key] = old_params[key]
                switched[node_id] = NodeSettingsModel(
                    node_id=node_id,
                    enabled=True,
                    mode=NodeConfigMode.BASIC,
                    active_preset=preset if isinstance(preset, str) else None,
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
            return self.__m_apply(lambda: self.m_build(profile, has_earbuds))
        except Exception as exc:
            return LoggedFailure.s_Unexpected(exc, RuntimeEventCategory.SETTINGS)
        finally:
            pass

    def m_skip(self) -> ServiceResult[dict[str, object]]:
        """Remember that the question was answered with "keep my settings"."""
        try:
            saved = self.__m_store.m_update_document(
                lambda document: SettingsDocumentEditor.s_ChangeGlobal(
                    document, {SettingsJsonKeys.USAGE_PROFILE: UsageProfile.SKIPPED.value}
                )
            )
            if saved.m_is_err():
                return saved.m_as_error()
            return ServiceResult.s_Ok({}, "")
        except Exception as exc:
            return LoggedFailure.s_Unexpected(exc, RuntimeEventCategory.SETTINGS)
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
