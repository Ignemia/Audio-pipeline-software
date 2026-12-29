"""Runs each audio block through the compiled graph and the audition monitor."""

import threading
from collections.abc import Callable
from typing import Any

import numpy as np

from src.dsp_core import (
    AudioNode,
    DspBaseConstants,
    DspLog,
    IAudioTapSink,
    IVoiceActivitySource,
    SampleRateRange,
    ServiceResult,
    StatusCode,
    VoiceActivityReason,
)
from src.dsp_graph.audio_graph_service import AudioGraphService
from src.dsp_graph.audio_pipeline_service.utils import (
    Pipeline_Evaluate_Chain,
    Pipeline_Inject_Reference,
    Pipeline_Set_Node_Rate,
)
from src.dsp_graph.audio_tap_fan_out import AudioTapFanOut
from src.dsp_graph.audition_constants import AuditionConstants
from src.dsp_graph.audition_selection import AuditionSelection
from src.dsp_graph.audition_shadow_pool import AuditionShadowPool
from src.dsp_graph.compiled_execution_plan import CompiledExecutionPlan
from src.dsp_graph.enums import AuditionMode
from src.dsp_graph.graph_constants import GraphConstants
from src.dsp_graph.node_worker_supervisor import NodeWorkerSupervisor
from src.dsp_graph.pipeline_block_output import PipelineBlockOutput
from src.dsp_graph.pipeline_fault_summary import PipelineFaultSummary
from src.dsp_math import FadeCurve, ParametricCrossfader, ScratchBuffer


class AudioPipelineService:
    """Evaluates Master DAG chain and dynamic 4-mode Audition monitor output."""

    def __init__(
        self,
        graph_service: AudioGraphService,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        buffer_size: int = DspBaseConstants.DEFAULT_BUFFER_SIZE,
    ) -> None:
        """Initialize pipeline executor with graph service and audition state."""
        try:
            self.__m_graph: AudioGraphService = graph_service
            self.m_sample_rate: int = sample_rate
            self.__m_crossfader: ParametricCrossfader = ParametricCrossfader(
                sample_rate, AuditionConstants.CROSSFADE_MS, buffer_size, FadeCurve.RAISED_COSINE
            )
            self.__m_shadow_pool: AuditionShadowPool = AuditionShadowPool()
            self.__m_active_selection: AuditionSelection = AuditionSelection()
            self.__m_prev_selection: AuditionSelection = AuditionSelection()
            self.__m_audition_nodes: tuple[AudioNode, ...] = ()
            self.__m_switch_lock: threading.Lock = threading.Lock()  # control threads only
            self.__m_scratch_monitor: np.ndarray = np.zeros(buffer_size, dtype=np.float32)
            self.__m_scratch_silence: np.ndarray = np.zeros(buffer_size, dtype=np.float32)
            self.__m_taps: AudioTapFanOut = AudioTapFanOut()
            self.__m_released_plan: CompiledExecutionPlan | None = None
            self.__m_wired_ids: frozenset[str] | None = None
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

    def m_get_graph(self) -> AudioGraphService:
        """Return underlying AudioGraphService."""
        try:
            return self.__m_graph
        except Exception as exc:
            raise RuntimeError("Graph unavailable") from exc
        finally:
            pass

    def m_get_shadow_pool(self) -> AuditionShadowPool:
        """Return underlying AuditionShadowPool."""
        try:
            return self.__m_shadow_pool
        except Exception as exc:
            raise RuntimeError("Shadow pool unavailable") from exc
        finally:
            pass

    def m_get_audition_selection(self) -> AuditionSelection:
        """Return currently active AuditionSelection."""
        try:
            return self.__m_active_selection
        except Exception:
            return AuditionSelection()
        finally:
            pass

    def m_switch_audition(
        self,
        selection: AuditionSelection,
        run_on_dsp_thread: Callable[[Callable[[], ServiceResult[bool]]], ServiceResult[bool]],
    ) -> ServiceResult[bool]:
        """Control thread: get the clones of the new selection ready, then switch.

        Building one can load a model; until then the monitor keeps what it plays and the master
        chain never waits. One request at a time: each prepares for what the last one left.
        """
        try:
            with self.__m_switch_lock:
                if not self.__m_prepare_clones(selection):
                    return ServiceResult.s_Err(
                        AuditionConstants.MSG_AUDITION_NOT_READY, StatusCode.ERROR, False
                    )
                return run_on_dsp_thread(lambda: self.m_set_audition_selection(selection))
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), code=StatusCode.ERROR, data=False)
        finally:
            pass

    def __m_prepare_clones(self, selection: AuditionSelection) -> bool:
        """Build or sync what selection needs in the table that plays it after the switch.

        That is the table of the running fade's old side, whose clones the DSP thread plays now.
        """
        try:
            if selection == self.__m_active_selection:
                return True
            plan = self.__m_graph.m_get_active_plan()
            incoming = self.__m_resolve_audition_chain(plan, selection)
            fading: tuple[AudioNode, ...] = ()
            if self.__m_crossfader.m_is_active():
                fading = self.__m_resolve_audition_chain(plan, self.__m_prev_selection)
            return self.__m_shadow_pool.m_prepare_clones(
                incoming, playing=fading, is_previous=True
            )
        except Exception:
            return False
        finally:
            pass

    def m_set_audition_selection(self, selection: AuditionSelection) -> ServiceResult[bool]:
        """DSP thread: switch audition target and arm a CROSSFADE_MS crossfade if target changed.

        The clones heard until now play the fade-out, so the sound goes on without a jump.
        """
        try:
            if selection is None:
                return ServiceResult.s_Err(
                    AuditionConstants.MSG_INVALID_AUDITION_MODE,
                    code=StatusCode.INVALID_PARAMETER,
                    data=False,
                )
            if selection == self.__m_active_selection:
                return ServiceResult.s_Ok(True, AuditionConstants.MSG_AUDITION_UPDATED)
            self.__m_prev_selection = self.__m_active_selection
            self.__m_active_selection = selection
            self.__m_shadow_pool.m_swap_tables()
            self.__m_audition_nodes = ()  # the next block lists the new clones
            self.__m_crossfader.m_start()
            return ServiceResult.s_Ok(True, AuditionConstants.MSG_AUDITION_UPDATED)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), code=StatusCode.ERROR, data=False)
        finally:
            pass

    def m_update_sample_rate(self, sample_rate: int) -> ServiceResult[bool]:
        """Audio starts: every node takes the rate and starts clean, and so do the solo clones.

        Blocks do not count while audio stands still, so the clones cannot see that gap.
        """
        try:
            if not SampleRateRange.s_Contains(sample_rate):
                return ServiceResult.s_Err(
                    f"Invalid sample rate: {sample_rate}",
                    code=StatusCode.INVALID_PARAMETER,
                    data=False,
                )
            self.m_sample_rate = sample_rate
            self.__m_crossfader.m_configure(sample_rate, AuditionConstants.CROSSFADE_MS)
            refused: list[str] = []
            for node in self.__m_graph.m_get_all_nodes():
                if not Pipeline_Set_Node_Rate(node, sample_rate):
                    refused.append(node.m_get_node_id())
            if not self.__m_shadow_pool.m_reset_all():
                refused.append(GraphConstants.PART_SOLO_CLONES)
            if refused:
                message = GraphConstants.MSG_RATE_REFUSED_BY.format(names=", ".join(refused))
                return ServiceResult.s_Err(message, data=False)
            return ServiceResult.s_Ok(True, "Pipeline sample rate updated")
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), code=StatusCode.ERROR, data=False)
        finally:
            pass

    def m_reset_all_nodes(self) -> bool:
        """Reset all registered nodes, audition shadow clones, and crossfade state."""
        try:
            self.__m_crossfader.m_reset()
            for node in self.__m_graph.m_get_all_nodes():
                node.m_reset()
                node.m_get_fault_state().m_clear()
            self.__m_shadow_pool.m_reset_all()
            return True
        except Exception:
            return False
        finally:
            pass

    def m_start_async_workers(self) -> int:
        """Start every graph and shadow-clone worker thread (engine start); returns the count."""
        try:
            started = NodeWorkerSupervisor.s_StartAll(self.__m_graph.m_get_all_nodes())
            return started + self.__m_shadow_pool.m_start_async_workers(self.m_sample_rate)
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
            return stopped + self.__m_shadow_pool.m_stop_async_workers()
        except Exception as exc:
            DspLog.s_Error(GraphConstants.MSG_WORKERS_FAILED, exc=exc)
            return 0
        finally:
            pass

    def m_get_voice_activity_sources(self) -> list[IVoiceActivitySource]:
        """Return the graph's broadcasting speech sources (audition shadow clones excluded)."""
        try:
            return [
                node
                for node in self.__m_graph.m_get_all_nodes()
                if isinstance(node, IVoiceActivitySource) and node.m_is_vad_broadcast_enabled()
            ]
        except Exception:
            return []
        finally:
            pass

    def m_prepare_voice_models(self, backend: str) -> list[tuple[IVoiceActivitySource, Any]]:
        """Off the DSP thread: load a detector for every source configured for backend.

        Cached solo clones are included, so solo and output use the same detector (KD-034).
        """
        try:
            prepared: list[tuple[IVoiceActivitySource, Any]] = []
            clones = [
                node
                for node in self.__m_shadow_pool.m_get_nodes()
                if isinstance(node, IVoiceActivitySource)
            ]
            for source in [*self.m_get_voice_activity_sources(), *clones]:
                token = source.m_prepare_vad_model(backend)
                if token is not None:
                    prepared.append((source, token))
            return prepared
        except Exception:
            return []
        finally:
            pass

    def m_reload_voice_models(
        self, prepared: list[tuple[IVoiceActivitySource, Any]]
    ) -> ServiceResult[bool]:
        """DSP thread: install prepared detectors; ERROR when none or a graph node's did not load.

        A clone does not count: if its settings changed meanwhile, its next sync rebuilds it.
        """
        try:
            results: list[bool] = []
            for source, token in prepared:
                loaded = source.m_reload_vad_model(token)
                if source.m_is_vad_broadcast_enabled():
                    results.append(loaded)
            if not results:
                return ServiceResult.s_Err(
                    GraphConstants.MSG_VOICE_MODELS_UNUSED, StatusCode.NO_DATA, data=False
                )
            if all(results):
                return ServiceResult.s_Ok(True, GraphConstants.MSG_VOICE_MODELS_LOADED)
            return ServiceResult.s_Err(
                GraphConstants.MSG_VOICE_MODELS_FALLBACK, StatusCode.ERROR, False
            )
        except Exception as exc:
            failure = f"Detector reload failed: {exc}"
            return ServiceResult.s_Err(failure, StatusCode.ERROR, data=False)
        finally:
            pass

    def __m_release_unwired_sources(self, plan: CompiledExecutionPlan) -> bool:
        """First block after a topology change: release unwired sources, resume returning nodes.

        A node that was out of the chain keeps old audio in its memory; one that comes back
        resumes like after a bypass (KD-024).
        """
        try:
            wired = plan.m_get_ordered_ids() if plan.m_has_complete_path() else ()
            before = self.__m_wired_ids
            for node in plan.m_get_all_nodes():
                node_id = node.m_get_node_id()
                if isinstance(node, IVoiceActivitySource) and node_id not in wired:
                    node.m_release_vad(VoiceActivityReason.BYPASS)
                if before is not None and node_id in wired and node_id not in before:
                    node.m_resume_after_gap()
            self.__m_wired_ids = frozenset(wired)
            self.__m_released_plan = plan
            return True
        except Exception as exc:  # tried again with the next block
            DspLog.s_RtException(GraphConstants.LOG_SLOT, exc)
            return False
        finally:
            pass

    def m_build_fault_summary(self) -> PipelineFaultSummary:
        """Summarize contained faults of graph nodes and the clones now being auditioned."""
        try:
            plan = self.__m_graph.m_get_active_plan()
            chain = plan.m_get_ordered_ids() if plan.m_has_complete_path() else ()
            return PipelineFaultSummary(
                self.__m_graph.m_get_all_nodes(), self.__m_audition_nodes, chain
            )
        except Exception as exc:
            DspLog.s_Error(GraphConstants.MSG_NO_FAULT_SUMMARY, exc=exc)
            return PipelineFaultSummary(())
        finally:
            pass

    def __m_resolve_ordered_subchain(
        self,
        plan: CompiledExecutionPlan,
        selected_ids: tuple[str, ...],
    ) -> tuple[AudioNode, ...]:
        """Collect selected nodes ordered by graph connections."""
        try:
            ordered_subchain = list(plan.m_get_subchain(selected_ids))
            seen_ids = {node.m_get_node_id() for node in ordered_subchain}
            for nid in selected_ids:
                if nid in seen_ids:
                    continue
                node = plan.m_get_node(nid)
                if node is not None:
                    ordered_subchain.append(node)
                    seen_ids.add(nid)
            return tuple(ordered_subchain)
        except Exception:
            return ()
        finally:
            pass

    def __m_resolve_audition_chain(
        self, plan: CompiledExecutionPlan, selection: AuditionSelection
    ) -> tuple[AudioNode, ...]:
        """Return the graph nodes whose clones a selection plays, in order (master: none)."""
        try:
            mode = selection.m_get_mode()
            if mode == AuditionMode.MASTER_OUTPUT:
                return ()
            selected_ids = selection.m_get_selected_ids()
            targets: tuple[AudioNode, ...] = ()
            if mode != AuditionMode.RAW_INPUT:
                targets = self.__m_resolve_ordered_subchain(plan, selected_ids)
                if (
                    mode != AuditionMode.SOLO_NODE
                    or GraphConstants.INPUT_NODE_ID in selected_ids
                ):
                    return targets
            in_node = plan.m_get_node(GraphConstants.INPUT_NODE_ID)
            if in_node is None:
                return targets
            return (in_node, *targets)
        except Exception as exc:
            raise RuntimeError("Failed to resolve audition chain") from exc
        finally:
            pass

    def __m_render_selection(
        self,
        raw_input: np.ndarray,
        master_output: np.ndarray,
        plan: CompiledExecutionPlan,
        selection: AuditionSelection,
        is_previous: bool = False,
        far_end_reference: np.ndarray | None = None,
        ref_has_signal: bool = False,
    ) -> tuple[np.ndarray, tuple[AudioNode, ...] | None]:
        """Return (monitor buffer, shadow chain) for the selected audition mode.

        Output mode returns the master sound and an empty chain; the other modes run on
        isolated shadow clones. Without them it is the master sound and None.
        """
        try:
            if selection.m_get_mode() == AuditionMode.MASTER_OUTPUT:
                return master_output, ()
            n = int(raw_input.shape[0])
            primaries = self.__m_resolve_audition_chain(plan, selection)
            shadow_chain = self.__m_shadow_pool.m_resolve_chain(primaries, is_previous)
            if shadow_chain is None:
                return master_output, None
            Pipeline_Inject_Reference(
                shadow_chain, far_end_reference, ref_has_signal, self.__m_scratch_silence, n
            )
            return Pipeline_Evaluate_Chain(raw_input, shadow_chain), shadow_chain
        except Exception as exc:
            DspLog.s_RtException(GraphConstants.LOG_SLOT, exc)
            return master_output, None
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
            n = int(raw_input.shape[0])
            active_tap = self.__m_taps if self.__m_taps.m_begin_block() else None
            if active_tap is not None:
                active_tap.m_offer(DspBaseConstants.TAP_RAW_ID, raw_input)
            self.__m_scratch_monitor = ScratchBuffer.s_Ensure(self.__m_scratch_monitor, n)
            self.__m_scratch_silence = ScratchBuffer.s_Ensure(self.__m_scratch_silence, n)
            self.__m_shadow_pool.m_begin_block()
            plan = self.__m_graph.m_get_active_plan()
            if plan is not self.__m_released_plan:
                self.__m_release_unwired_sources(plan)
            active_sel = self.__m_active_selection
            ordered_nodes = plan.m_get_ordered_nodes()
            if plan.m_has_complete_path() and ordered_nodes:
                Pipeline_Inject_Reference(
                    ordered_nodes,
                    far_end_reference,
                    ref_has_signal,
                    self.__m_scratch_silence,
                    n,
                )
                master = Pipeline_Evaluate_Chain(raw_input, ordered_nodes, active_tap)
            else:
                master = self.__m_scratch_silence[:n]
            next_mon, heard_clones = self.__m_render_selection(
                raw_input,
                master,
                plan,
                active_sel,
                is_previous=False,
                far_end_reference=far_end_reference,
                ref_has_signal=ref_has_signal,
            )
            self.__m_audition_nodes = heard_clones or ()
            heard = active_sel if heard_clones is not None else AuditionSelection()  # the master
            if self.__m_crossfader.m_is_active():
                prev_mon, _ = self.__m_render_selection(
                    raw_input,
                    master,
                    plan,
                    self.__m_prev_selection,
                    is_previous=True,
                    far_end_reference=far_end_reference,
                    ref_has_signal=ref_has_signal,
                )
                monitor = self.__m_scratch_monitor[:n]  # every consumer copies it in this block
                self.__m_crossfader.m_blend_into(prev_mon, next_mon, monitor, n)
            else:
                monitor = next_mon
            return PipelineBlockOutput(
                master_buffer=master,
                monitor_buffer=monitor,
                audition_label=heard.m_get_display_label(),
                executed_nodes=ordered_nodes,
                audition_nodes=self.__m_audition_nodes,
            )
        except Exception as exc:
            raise RuntimeError("AudioPipelineService.m_process_block failed") from exc
        finally:
            pass
