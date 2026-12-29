"""Ends a running A/B recording and saves it with what is known about the echo canceller."""

from src.audio.dual_track_recorder_service import DualTrackRecorderService
from src.audio.enums import AudioEngineStatus
from src.audio.loopback_reference_service import LoopbackReferenceService
from src.audio.recorder_constants import RecorderConstants
from src.audio.recording_manifest import RecordingManifest
from src.diagnostics import LoggedFailure, RuntimeEventCategory
from src.dsp_core import IEchoReductionSource, NodeIds, ServiceResult, StatusCode
from src.dsp_graph import AudioPipelineService


class TakeFinisher:
    """Saves the running take, for the user or because its microphone stopped."""

    def __init__(
        self,
        recorder: DualTrackRecorderService | None,
        pipeline: AudioPipelineService,
        loopback: LoopbackReferenceService,
    ) -> None:
        """Bind the recorder and what the description of a take is made from."""
        try:
            self.__m_recorder: DualTrackRecorderService | None = recorder
            self.__m_pipeline: AudioPipelineService = pipeline
            self.__m_loopback: LoopbackReferenceService = loopback
        except Exception as exc:
            raise RuntimeError(f"Failed initializing TakeFinisher: {exc}") from exc
        finally:
            pass

    def __m_read_echo_facts(self) -> tuple[float | None, str]:
        """Return the echo reduction in dB and the captured speaker; (None, '') while it is off."""
        try:
            node = self.__m_pipeline.m_get_graph().m_get_node(NodeIds.AEC).m_get_data()
            if not isinstance(node, IEchoReductionSource) or not node.m_is_enabled():
                return (None, "")
            return (node.m_get_echo_reduction_db(), self.__m_loopback.m_get_active_device_name())
        except Exception:  # the take is worth more than this detail
            return (None, "")
        finally:
            pass

    def m_finish(
        self, notice: str = "", take_id: str = ""
    ) -> ServiceResult[RecordingManifest]:
        """End and save the running take; a notice says why it ended without the user.

        With a take_id only that take is ended.
        """
        try:
            if self.__m_recorder is None:
                return ServiceResult.s_Err(
                    RecorderConstants.MSG_NOT_RECORDING, code=StatusCode.INVALID_PARAMETER
                )
            reduction_db, speaker = self.__m_read_echo_facts()
            return self.__m_recorder.m_stop_recording(
                aec_avg_erle_db=reduction_db,
                loopback_device_name=speaker,
                notice=notice,
                take_id=take_id,
            )
        except Exception as exc:
            return LoggedFailure.s_Unexpected(exc, RuntimeEventCategory.RECORDING)
        finally:
            pass

    def m_end_full_take(self, take_id: str) -> bool:
        """Save a take that can hold no more sound; False when it has ended already."""
        try:
            return self.m_finish(take_id=take_id).m_is_ok()
        except Exception:
            return False
        finally:
            pass

    def m_end_with_microphone(self, end_status: AudioEngineStatus) -> bool:
        """Save a running take when the engine closes its microphone; False when none was saved.

        Sound from after the break would be joined to it without a mark.
        """
        try:
            if self.__m_recorder is None or not self.__m_recorder.m_is_recording():
                return False
            is_lost = end_status == AudioEngineStatus.INPUT_LOST
            return self.m_finish(
                RecorderConstants.NOTICE_MIC_LOST
                if is_lost
                else RecorderConstants.NOTICE_MIC_CHANGED
            ).m_is_ok()
        except Exception:
            return False
        finally:
            pass
