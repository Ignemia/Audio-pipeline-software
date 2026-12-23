"""Applies the answer to "What do you mostly do?" as one change."""

from collections.abc import Callable
from typing import ClassVar

from src.config.default_settings_factory import DefaultSettingsFactory
from src.config.enums import OverarchingPresetId, UsageProfile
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
    """Sound devices, the noise removal model and where it runs stay as the user set them."""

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
    CHAIN_PLACES: tuple[tuple[float, float], ...] = (
        (40.0, 70.0),
        (270.0, 70.0),
        (500.0, 70.0),
        (730.0, 70.0),
        (960.0, 70.0),
        (960.0, 235.0),
        (730.0, 235.0),
        (500.0, 235.0),
    )
    OTHER_PLACES_X: float = 40.0
    OTHER_PLACES_Y: float = 400.0
    OTHER_PLACES_STEP: float = 200.0

    def __init__(
        self,
        state_store: PipelineStateStoreService,
        apply: Callable[[UserSettingsDocument], ServiceResult[dict[str, object]]],
    ) -> None:
        """apply validates a whole document, makes it live and saves it; or changes nothing."""
        try:
            self.__m_store: PipelineStateStoreService = state_store
            self.__m_apply: Callable[
                [UserSettingsDocument], ServiceResult[dict[str, object]]
            ] = apply
        except Exception as exc:
            raise RuntimeError("Failed to initialize UsageProfileService") from exc
        finally:
            pass

    @staticmethod
    def c_Section(parent: dict[str, object], key: str) -> dict[str, object]:
        """Return a nested object of a settings document."""
        try:
            found = parent.setdefault(key, {})
            if not isinstance(found, dict):
                raise TypeError(key)
            return found
        except Exception as exc:
            raise ValueError(f"Settings section missing: {key}") from exc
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
            section = UsageProfileService.c_Section
            raw = self.__m_store.m_get_state_dict()
            UsageProfileService.c_WriteNodes(raw, nodes)
            UsageProfileService.c_WriteGraph(raw, list(nodes))
            shared = section(raw, SettingsJsonKeys.GLOBAL)
            shared[SettingsJsonKeys.USAGE_PROFILE] = profile.value
            shared[SettingsJsonKeys.ACTIVE_OVERARCHING] = OverarchingPresetId.CUSTOM.value
            return UserSettingsDocument.s_FromDict(raw, strict=True)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR)
        finally:
            pass

    @staticmethod
    def c_WriteNodes(raw: dict[str, object], nodes: dict[str, dict[str, object]]) -> bool:
        """Switch the profile's nodes on with its parameters, keeping the KEPT ones."""
        try:
            section = UsageProfileService.c_Section
            saved = section(raw, SettingsJsonKeys.NODES)
            for node_id, params in nodes.items():
                entry = section(saved, node_id)
                before = section(entry, SettingsJsonKeys.PARAMS)
                for key in UsageProfileService.KEPT.get(node_id, ()):
                    params[key] = before.get(key, params.get(key))
                entry.update(
                    {
                        SettingsJsonKeys.ENABLED: True,
                        SettingsJsonKeys.BYPASSED: False,
                        SettingsJsonKeys.ACTIVE_PRESET: None,
                        SettingsJsonKeys.PARAMS: params,
                    }
                )
            return True
        except Exception as exc:
            raise ValueError(f"Profile nodes failed: {exc}") from exc
        finally:
            pass

    @staticmethod
    def c_WriteGraph(raw: dict[str, object], node_ids: list[str]) -> bool:
        """Wire the nodes in a row, listen at the output and lay them out."""
        try:
            section = UsageProfileService.c_Section
            chain = [GraphConstants.INPUT_NODE_ID, *node_ids, GraphConstants.OUTPUT_NODE_ID]
            graph = section(raw, SettingsJsonKeys.GRAPH)
            graph[SettingsJsonKeys.ACTIVE_NODES] = chain
            graph[SettingsJsonKeys.EDGES] = [
                GraphEdge(source, target).m_to_dict()
                for source, target in zip(chain, chain[1:], strict=False)
            ]
            output = AuditionSelection.s_FromNodeIds([GraphConstants.OUTPUT_NODE_ID])
            graph[SettingsJsonKeys.AUDITION] = output.m_to_dict()
            places = UsageProfileService.c_Places(chain)
            section(section(raw, SettingsJsonKeys.LAYOUT), SettingsJsonKeys.NODE_POSITIONS).update(
                places
            )
            return True
        except Exception as exc:
            raise ValueError(f"Profile wiring failed: {exc}") from exc
        finally:
            pass

    @staticmethod
    def c_Places(chain: list[str]) -> dict[str, dict[str, float]]:
        """Return canvas positions: the chain on top, unused nodes in a row below."""
        try:
            dom = DefaultSettingsFactory.s_ToDomNodeId
            places = {
                dom(node_id): {"x": x, "y": y}
                for node_id, (x, y) in zip(chain, UsageProfileService.CHAIN_PLACES, strict=False)
            }
            service = UsageProfileService
            others = [
                node for node in DefaultSettingsFactory.DEFAULT_NODE_PARAMS if node not in chain
            ]
            for index, node_id in enumerate(others):
                x = service.OTHER_PLACES_X + index * service.OTHER_PLACES_STEP
                places[dom(node_id)] = {"x": x, "y": service.OTHER_PLACES_Y}
            return places
        except Exception:
            return {}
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
                {SettingsJsonKeys.USAGE_PROFILE: UsageProfile.SKIPPED.value}, propagate_mode=False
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
