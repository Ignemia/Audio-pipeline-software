"""Runs each audio block through the compiled graph and the audition monitor."""

from collections.abc import Callable

import numpy as np

from src.dsp_core import (
    DspBaseConstants,
    DspLog,
    IAudioTapSink,
    IVoiceActivitySource,
    SampleRateRange,
    ServiceResult,
    StatusCode,
)
from src.dsp_graph.audio_pipeline_service.utils import Pipeline_Set_Node_Rate
from src.dsp_graph.audio_tap_fan_out import AudioTapFanOut
from src.dsp_graph.audition_constants import AuditionConstants
from src.dsp_graph.audition_renderer import AuditionRenderer
from src.dsp_graph.audition_selection import AuditionSelection
from src.dsp_graph.audition_shadow_pool import AuditionShadowPool
from src.dsp_graph.chain_executor import ChainExecutor
from src.dsp_graph.chain_membership_tracker import ChainMembershipTracker
from src.dsp_graph.graph_constants import GraphConstants
from src.dsp_graph.i_node_graph_view import INodeGraphView
from src.dsp_graph.node_worker_supervisor import NodeWorkerSupervisor
from src.dsp_graph.pipeline_block_output import PipelineBlockOutput
from src.dsp_graph.pipeline_fault_summary import PipelineFaultSummary
from src.dsp_graph.prepared_voice_model import PreparedVoiceModel
from src.dsp_graph.voice_model_reloader import VoiceModelReloader
from src.dsp_graph.wiring_change_fader import WiringChangeFader
from src.dsp_math import ScratchBuffer


class AudioPipelineService:
    """Runs the master chain with its taps; AuditionRenderer makes the monitor sound from it."""

    def __init__(
        self,
        graph_service: INodeGraphView,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        buffer_size: int = DspBaseConstants.DEFAULT_BUFFER_SIZE,
    ) -> None:
        """Bind the graph and create the parts for audition, detectors and chain changes."""
        try:
            self.__m_graph: INodeGraphView = graph_service
            self.m_sample_rate: int = sample_rate
            self.__m_audition: AuditionRenderer = AuditionRenderer(
                graph_service, sample_rate, buffer_size
            )
            self.__m_voice_models: VoiceModelReloader = VoiceModelReloader(
                graph_service, self.__m_audition.m_get_shadow_pool()
            )
            self.__m_membership: ChainMembershipTracker = ChainMembershipTracker()
            self.__m_wiring: WiringChangeFader = WiringChangeFader(sample_rate, buffer_size)
            self.__m_scratch_silence: np.ndarray = np.zeros(buffer_size, dtype=np.float32)
            self.__m_taps: AudioTapFanOut = AudioTapFanOut()
        except Exception as exc:
            raise RuntimeError("Failed to initialize AudioPipelineService") from exc
        finally:
            pass

    def m_add_tap_sink(self, sink: IAudioTapSink) -> bool:
        """Offer the raw input and every master-chain output to one more listener."""
        try:
            return self.__m_taps.m_add_sink(sink)
        except Exception:
            return False
        finally:
            pass

    def m_remove_tap_sink(self, sink: IAudioTapSink) -> bool:
        """Stop offering audio to this listener."""
        try:
            return self.__m_taps.m_remove_sink(sink)
        except Exception:
            return False
        finally:
            pass

    def m_get_graph(self) -> INodeGraphView:
        """Return the graph to look nodes up in; the audio side never changes it."""
        try:
            return self.__m_graph
        except Exception as exc:
            raise RuntimeError("Graph unavailable") from exc
        finally:
            pass

    def m_get_shadow_pool(self) -> AuditionShadowPool:
        """Return underlying AuditionShadowPool."""
        try:
            return self.__m_audition.m_get_shadow_pool()
        except Exception as exc:
            raise RuntimeError("Shadow pool unavailable") from exc
        finally:
            pass

    def m_get_audition_selection(self) -> AuditionSelection:
        """Return currently active AuditionSelection."""
        try:
            return self.__m_audition.m_get_selection()
        except Exception:
            return AuditionSelection()
        finally:
            pass

    def m_switch_audition(
        self,
        selection: AuditionSelection,
        run_on_dsp_thread: Callable[[Callable[[], ServiceResult[bool]]], ServiceResult[bool]],
    ) -> ServiceResult[bool]:
        """Control thread: get the clones of the new selection ready, then switch."""
        try:
            return self.__m_audition.m_switch(selection, run_on_dsp_thread)
        except Exception as exc:
            DspLog.s_Error(AuditionConstants.MSG_AUDITION_FAILED, exc=exc)
            return ServiceResult.s_Err(AuditionConstants.MSG_AUDITION_FAILED, data=False)
        finally:
            pass

    def m_set_audition_selection(self, selection: AuditionSelection) -> ServiceResult[bool]:
        """DSP thread: switch the audition target; the change is crossfaded."""
        try:
            return self.__m_audition.m_set_selection(selection)
        except Exception as exc:
            DspLog.s_Error(AuditionConstants.MSG_AUDITION_FAILED, exc=exc)
            return ServiceResult.s_Err(AuditionConstants.MSG_AUDITION_FAILED, data=False)
        finally:
            pass

    def m_update_sample_rate(self, sample_rate: int) -> ServiceResult[bool]:
        """Audio starts: every node takes the rate and starts clean, and so do the solo clones.

        Blocks do not count while audio stands still, so the clones cannot see that gap.
        """
        try:
            if not SampleRateRange.s_Contains(sample_rate):
                return ServiceResult.s_Err(
                    GraphConstants.MSG_INVALID_SAMPLE_RATE.format(rate=sample_rate),
                    code=StatusCode.INVALID_PARAMETER,
                    data=False,
                )
            self.m_sample_rate = sample_rate
            refused: list[str] = []
            for node in self.__m_graph.m_get_all_nodes():
                if not Pipeline_Set_Node_Rate(node, sample_rate):
                    refused.append(node.m_get_node_id())
            if not self.__m_audition.m_configure_rate(sample_rate):
                refused.append(GraphConstants.PART_SOLO_CLONES)
            if not self.__m_wiring.m_configure(sample_rate):
                refused.append(GraphConstants.PART_WIRING_FADE)
            if refused:
                message = GraphConstants.MSG_RATE_REFUSED_BY.format(names=", ".join(refused))
                return ServiceResult.s_Err(message, data=False)
            return ServiceResult.s_Ok(True, GraphConstants.MSG_RATE_UPDATED)
        except Exception as exc:
            DspLog.s_Error(GraphConstants.MSG_RATE_REFUSED, exc=exc)
            return ServiceResult.s_Err(GraphConstants.MSG_RATE_REFUSED, data=False)
        finally:
            pass

    def m_start_async_workers(self) -> int:
        """Start every graph and shadow-clone worker thread (engine start); returns the count."""
        try:
            started = NodeWorkerSupervisor.s_StartAll(self.__m_graph.m_get_all_nodes())
            return started + self.m_get_shadow_pool().m_start_async_workers(self.m_sample_rate)
        except Exception as exc:
            DspLog.s_Error(GraphConstants.MSG_WORKERS_FAILED, exc=exc)
            return 0
        finally:
            pass

    def m_stop_async_workers(self) -> int:
        """Join every graph and shadow-clone worker thread (engine stop); returns the count.

        The clones come last: one that is prepared meanwhile follows its original.
        """
        try:
            stopped = NodeWorkerSupervisor.s_StopAll(self.__m_graph.m_get_all_nodes())
            return stopped + self.m_get_shadow_pool().m_stop_async_workers()
        except Exception as exc:
            DspLog.s_Error(GraphConstants.MSG_WORKERS_FAILED, exc=exc)
            return 0
        finally:
            pass

    def m_get_voice_activity_sources(self) -> list[IVoiceActivitySource]:
        """Return the graph's broadcasting speech sources (audition shadow clones excluded)."""
        try:
            return self.__m_voice_models.m_get_sources()
        except Exception:
            return []
        finally:
            pass

    def m_prepare_voice_models(self, backend: str) -> list[PreparedVoiceModel]:
        """Off the DSP thread: load a detector for every source configured for backend."""
        try:
            return self.__m_voice_models.m_prepare(backend)
        except Exception as exc:
            raise RuntimeError(f"The speech detectors could not be prepared: {exc}") from exc
        finally:
            pass

    def m_reload_voice_models(
        self, prepared: list[PreparedVoiceModel]
    ) -> ServiceResult[bool]:
        """DSP thread: install the prepared detectors."""
        try:
            return self.__m_voice_models.m_reload(prepared)
        except Exception as exc:
            DspLog.s_Error(GraphConstants.MSG_DETECTOR_FAILED, exc=exc)
            return ServiceResult.s_Err(GraphConstants.MSG_DETECTOR_FAILED, data=False)
        finally:
            pass

    def m_build_fault_summary(self) -> PipelineFaultSummary:
        """Summarize contained faults of graph nodes and the clones now being auditioned."""
        try:
            plan = self.__m_graph.m_get_active_plan()
            chain = plan.m_ordered_ids if plan.m_has_complete_path else ()
            heard_clones = self.__m_audition.m_get_heard_nodes()
            return PipelineFaultSummary(self.__m_graph.m_get_all_nodes(), heard_clones, chain)
        except Exception as exc:
            DspLog.s_Error(GraphConstants.MSG_NO_FAULT_SUMMARY, exc=exc)
            return PipelineFaultSummary(())
        finally:
            pass

    def m_process_block(
        self,
        raw_input: np.ndarray,
        far_end_reference: np.ndarray | None = None,
        ref_has_signal: bool = False,
    ) -> PipelineBlockOutput:
        """Compute Master DAG output and crossfaded Monitor output for one block."""
        try:
            block_length = int(raw_input.shape[0])
            active_tap = self.__m_taps if self.__m_taps.m_begin_block() else None
            if active_tap is not None:
                active_tap.m_offer(DspBaseConstants.TAP_RAW_ID, raw_input)
            self.__m_scratch_silence = ScratchBuffer.s_Ensure(
                self.__m_scratch_silence, block_length
            )
            silence = self.__m_scratch_silence[:block_length]
            self.__m_audition.m_begin_block(block_length)
            plan = self.__m_graph.m_get_active_plan()
            self.__m_membership.m_follow(plan)
            reference = far_end_reference if far_end_reference is not None else silence
            is_reference_heard = ref_has_signal and far_end_reference is not None
            ordered_nodes = plan.m_ordered_nodes
            master = silence
            heard_nodes = ordered_nodes if plan.m_has_complete_path else ()
            if heard_nodes:
                ChainExecutor.s_BindReference(heard_nodes, reference, is_reference_heard)
                master = ChainExecutor.s_Run(raw_input, heard_nodes, active_tap)
            master = self.__m_wiring.m_join(heard_nodes, master)
            monitor, label = self.__m_audition.m_render(
                raw_input, master, plan, reference, is_reference_heard
            )
            return PipelineBlockOutput(
                m_master_buffer=master,
                m_monitor_buffer=monitor,
                m_audition_label=label,
                m_executed_nodes=ordered_nodes,
                m_audition_nodes=self.__m_audition.m_get_heard_nodes(),
                m_is_master_heard=self.__m_audition.m_is_master_heard(),
            )
        except Exception as exc:
            raise RuntimeError("AudioPipelineService.m_process_block failed") from exc
        finally:
            pass
