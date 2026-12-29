"""Builds the answer of GET /api/state."""

import os
from collections.abc import Callable

from src.api.api_response_keys import ApiResponseKeys
from src.api.audio_stream_constants import AudioStreamConstants
from src.api.engine_state_report.utils import (
    Api_Count_Microphone_Losses,
    Api_Describe_Dsp_Errors,
)
from src.api.environment_report import EnvironmentReport
from src.api.graph_topology_serializer import GraphTopologySerializer
from src.audio import AudioEngineService, DualTrackRecorderService
from src.config import (
    ISettingsDocumentStore,
    RuntimeEnvironmentPolicy,
    SettingsAnswerBuilder,
)
from src.dsp_core import ServiceResult
from src.dsp_graph import AudioPipelineService


class EngineStateReport:
    """Collects engine, graph, audition, monitor stream, recorder and settings state."""

    def __init__(
        self,
        engine: AudioEngineService,
        pipeline: AudioPipelineService,
        recorder: DualTrackRecorderService,
        state_store: ISettingsDocumentStore | None = None,
        env_policy: RuntimeEnvironmentPolicy | None = None,
        get_voice_delays: Callable[[], ServiceResult[dict[str, object]]] | None = None,
    ) -> None:
        """Bind the services; get_voice_delays returns the delay fields of the state."""
        try:
            self.__m_engine: AudioEngineService = engine
            self.__m_pipeline: AudioPipelineService = pipeline
            self.__m_recorder: DualTrackRecorderService = recorder
            self.__m_state_store: ISettingsDocumentStore | None = state_store
            self.__m_env_policy: RuntimeEnvironmentPolicy = (
                env_policy if env_policy is not None else RuntimeEnvironmentPolicy()
            )
            self.__m_get_voice_delays: Callable[[], ServiceResult[dict[str, object]]] | None = (
                get_voice_delays
            )
        except Exception:
            raise
        finally:
            pass

    def m_describe(self) -> dict[str, object]:
        """Return the state of the whole app as GET /api/state sends it."""
        try:
            loopback = self.__m_engine.m_get_loopback_service()
            graph = self.__m_pipeline.m_get_graph()
            result: dict[str, object] = {
                ApiResponseKeys.ENGINE_STATUS: self.__m_engine.m_get_status().value,
                ApiResponseKeys.INSTANCE: os.getpid(),
                ApiResponseKeys.ENGINE_CONFIG: self.__m_engine.m_get_config().m_to_dict(),
                ApiResponseKeys.DSP_ERRORS: Api_Describe_Dsp_Errors(self.__m_engine),
                ApiResponseKeys.MICROPHONE_LOSSES: Api_Count_Microphone_Losses(self.__m_engine),
                ApiResponseKeys.DSP_HEALTH: self.__m_engine.m_get_dsp_health(),
                ApiResponseKeys.LOOPBACK: loopback.m_get_status_dict(),
                ApiResponseKeys.MONITOR_STREAM_URL: AudioStreamConstants.ROUTE_MONITOR_STREAM,
                ApiResponseKeys.RECORDER_STATUS: self.__m_recorder.m_get_status().value,
                ApiResponseKeys.IS_RECORDING: self.__m_recorder.m_is_recording(),
                ApiResponseKeys.RECORDING_SEC: self.__m_recorder.m_get_recorded_sec(),
                ApiResponseKeys.AUDITION: self.__m_pipeline.m_get_audition_selection().m_to_dict(),
                ApiResponseKeys.GRAPH: GraphTopologySerializer.s_ToDict(graph),
                ApiResponseKeys.ENVIRONMENT: EnvironmentReport.s_Describe(
                    self.__m_env_policy, graph
                ),
            }
            if self.__m_get_voice_delays is not None:
                delays = self.__m_get_voice_delays()
                if delays.m_is_ok():  # left out on an error: the page shows a dash
                    result.update(delays.m_get_data() or {})
            if self.__m_state_store is not None:
                result[ApiResponseKeys.SETTINGS] = self.__m_state_store.m_get_state_dict()
                result = SettingsAnswerBuilder.s_WithStatus(self.__m_state_store, result)
            return result
        except Exception:
            raise
        finally:
            pass
