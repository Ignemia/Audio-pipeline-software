"""Audio pipeline service."""

import numpy as np

from src.dsp_core import (
    AudioNode,
    DspBaseConstants,
    IReferenceAwareNode,
    ServiceResult,
    StatusCode,
)
from src.dsp_graph.audio_graph_service import AudioGraphService
from src.dsp_graph.audition_constants import AuditionConstants
from src.dsp_graph.audition_mode import AuditionMode
from src.dsp_graph.audition_selection import AuditionSelection
from src.dsp_graph.audition_shadow_pool import AuditionShadowPool
from src.dsp_graph.compiled_execution_plan import CompiledExecutionPlan
from src.dsp_graph.crossfade_mixer import CrossfadeMixer
from src.dsp_graph.graph_constants import GraphConstants
from src.dsp_graph.pipeline_block_output import PipelineBlockOutput
from src.dsp_graph.pipeline_fault_summary import PipelineFaultSummary
from src.dsp_math import LevelMeter, ScratchBuffer


class AudioPipelineService:
    """Evaluates Master DAG chain and dynamic 4-mode Audition monitor output with 5 ms crossfade."""

    def __init__(
        self,
        graph_service: AudioGraphService,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        buffer_size: int = DspBaseConstants.DEFAULT_BUFFER_SIZE,
    ) -> None:
        self._graph: AudioGraphService = graph_service
        self.m_sample_rate: int = sample_rate
        self._crossfader: CrossfadeMixer = CrossfadeMixer(sample_rate=sample_rate)
        self._shadow_pool: AuditionShadowPool = AuditionShadowPool()
        self._active_selection: AuditionSelection = AuditionSelection()
        self._prev_selection: AuditionSelection = AuditionSelection()
        self._scratch_monitor: np.ndarray = np.zeros(buffer_size, dtype=np.float32)
        self._scratch_silence: np.ndarray = np.zeros(buffer_size, dtype=np.float32)

    def get_graph(self) -> AudioGraphService:
        """Return underlying AudioGraphService."""
        return self._graph

    def get_shadow_pool(self) -> AuditionShadowPool:
        """Return underlying AuditionShadowPool for testing and lifecycle resets."""
        return self._shadow_pool

    def get_audition_selection(self) -> AuditionSelection:
        """Return currently active AuditionSelection."""
        return self._active_selection

    def set_audition_selection(self, selection: AuditionSelection) -> ServiceResult[bool]:
        """Switch audition target and arm a 5 ms raised-cosine crossfade if target changed."""
        if selection == self._active_selection:
            return ServiceResult.s_Ok(True, AuditionConstants.MSG_AUDITION_UPDATED)
        self._prev_selection = self._active_selection
        self._active_selection = selection
        self._crossfader.trigger_transition()
        return ServiceResult.s_Ok(True, AuditionConstants.MSG_AUDITION_UPDATED)

    def update_sample_rate(self, sample_rate: int) -> ServiceResult[bool]:
        """Propagate new sample rate to crossfader and every registered node."""
        if (
            sample_rate < DspBaseConstants.MIN_SAMPLE_RATE
            or sample_rate > DspBaseConstants.MAX_SAMPLE_RATE
        ):
            return ServiceResult.s_Err(
                f"Invalid sample rate: {sample_rate}",
                code=StatusCode.INVALID_PARAMETER,
                data=False,
            )
        self.m_sample_rate = sample_rate
        self._crossfader.configure(sample_rate=sample_rate)
        for node in self._graph.get_all_nodes():
            node.m_set_sample_rate(sample_rate)
        return ServiceResult.s_Ok(True, "Pipeline sample rate updated")

    def reset_all_nodes(self) -> bool:
        """Reset all registered nodes, audition shadow clones, and crossfade state."""
        self._crossfader.reset()
        for node in self._graph.get_all_nodes():
            node.m_reset()
            node.m_get_fault_state().m_clear()
        self._shadow_pool.reset_all()
        return True

    def build_fault_summary(self) -> PipelineFaultSummary:
        """Summarize contained node faults (counts, tripped nodes) for health reporting."""
        return PipelineFaultSummary(self._graph.get_all_nodes())

    def _ensure_scratch_capacity(self, block_len: int) -> bool:
        """Resize pre-allocated scratch buffers only if block size grows."""
        self._scratch_monitor = ScratchBuffer.s_Ensure(self._scratch_monitor, block_len)
        self._scratch_silence = ScratchBuffer.s_Ensure(self._scratch_silence, block_len)
        return True

    def _inject_reference(
        self,
        nodes: tuple[AudioNode, ...],
        ref_buffer: np.ndarray | None,
        has_signal: bool,
        block_len: int,
    ) -> bool:
        """Bind single-popped far-end reference buffer onto any IReferenceAwareNode cleanly."""
        bound = False
        effective_ref = ref_buffer if ref_buffer is not None else self._scratch_silence[:block_len]
        effective_sig = has_signal if ref_buffer is not None else False
        for node in nodes:
            if isinstance(node, IReferenceAwareNode):
                node.m_set_reference_buffer(effective_ref, effective_sig)
                bound = True
        return bound

    def _evaluate_chain(
        self,
        raw_input: np.ndarray,
        nodes: tuple[AudioNode, ...],
    ) -> np.ndarray:
        """Run an ordered tuple of AudioNodes sequentially starting from raw_input and record per-
        node
        dBFS.
        """
        signal = raw_input
        for node in nodes:
            signal = node.m_process(signal)
            node.m_get_telemetry().m_update_levels(
                peak_dbfs=LevelMeter.s_PeakDbfs(signal),
                rms_dbfs=LevelMeter.s_RmsDbfs(signal),
            )
        return signal

    def _resolve_ordered_subchain(
        self,
        plan: CompiledExecutionPlan,
        selected_ids: tuple[str, ...],
    ) -> tuple[AudioNode, ...]:
        """Collect only selected nodes ordered by graph connections, appending off-path selections.
        """
        ordered_subchain = list(plan.get_subchain(selected_ids))
        seen_ids = {node.m_get_node_id() for node in ordered_subchain}
        for nid in selected_ids:
            if nid in seen_ids:
                continue
            res = self._graph.get_node(nid)
            node = res.m_get_data()
            if res.m_is_ok() and node is not None:
                ordered_subchain.append(node)
                seen_ids.add(nid)
        return tuple(ordered_subchain)

    def _render_selection(
        self,
        raw_input: np.ndarray,
        master_output: np.ndarray,
        plan: CompiledExecutionPlan,
        selection: AuditionSelection,
        is_previous: bool = False,
        far_end_reference: np.ndarray | None = None,
        ref_has_signal: bool = False,
    ) -> tuple[np.ndarray, tuple[AudioNode, ...]]:
        """Render monitor buffer on isolated shadow clones for all 4 audition modes."""
        mode = selection.get_mode()
        if mode == AuditionMode.MASTER_OUTPUT:
            return master_output, ()

        n = int(raw_input.shape[0])
        if mode == AuditionMode.RAW_INPUT:
            # Mic Input open: process through input node clone so input gain & phase apply live
            in_res = self._graph.get_node(GraphConstants.INPUT_NODE_ID)
            in_node = in_res.m_get_data()
            if in_res.m_is_err() or in_node is None:
                return raw_input, ()
            shadow_in = self._shadow_pool.resolve_shadow_node(in_node, is_previous=is_previous)
            self._inject_reference((shadow_in,), far_end_reference, ref_has_signal, n)
            return self._evaluate_chain(raw_input, (shadow_in,)), (shadow_in,)

        selected_ids = selection.get_selected_ids()
        if mode == AuditionMode.SOLO_NODE:
            # Solo non-output node: evaluate direct input -> target node (skipping intermediate
            # nodes)
            targets = self._resolve_ordered_subchain(plan, selected_ids)
            chain_nodes: list[AudioNode] = []
            if GraphConstants.INPUT_NODE_ID not in selected_ids:
                in_res = self._graph.get_node(GraphConstants.INPUT_NODE_ID)
                in_node = in_res.m_get_data()
                if in_res.m_is_ok() and in_node is not None:
                    chain_nodes.append(in_node)
            chain_nodes.extend(targets)
            ordered_subchain = tuple(chain_nodes)
        else:
            # MULTI_SUBCHAIN: evaluate strictly selected nodes in topological connection order
            ordered_subchain = self._resolve_ordered_subchain(plan, selected_ids)

        shadow_chain = tuple(
            self._shadow_pool.resolve_shadow_node(node, is_previous=is_previous)
            for node in ordered_subchain
        )
        self._inject_reference(shadow_chain, far_end_reference, ref_has_signal, n)
        return self._evaluate_chain(raw_input, shadow_chain), shadow_chain

    def process_block(
        self,
        raw_input: np.ndarray,
        far_end_reference: np.ndarray | None = None,
        ref_has_signal: bool = False,
    ) -> PipelineBlockOutput:
        """Compute Master DAG output and crossfaded Monitor Audition output for one audio block."""
        n = int(raw_input.shape[0])
        self._ensure_scratch_capacity(n)

        plan = self._graph.get_active_plan()
        active_sel = self._active_selection
        ordered_nodes = plan.get_ordered_nodes()

        if plan.has_complete_path() and ordered_nodes:
            self._inject_reference(ordered_nodes, far_end_reference, ref_has_signal, n)
            master = self._evaluate_chain(raw_input, ordered_nodes)
        else:
            master = self._scratch_silence[:n]

        next_mon, active_audition_nodes = self._render_selection(
            raw_input,
            master,
            plan,
            active_sel,
            is_previous=False,
            far_end_reference=far_end_reference,
            ref_has_signal=ref_has_signal,
        )

        if self._crossfader.is_transitioning():
            prev_mon, _ = self._render_selection(
                raw_input,
                master,
                plan,
                self._prev_selection,
                is_previous=True,
                far_end_reference=far_end_reference,
                ref_has_signal=ref_has_signal,
            )
            out_view = self._scratch_monitor[:n]
            self._crossfader.blend(prev_mon, next_mon, out_view)
            monitor = out_view.copy()
        else:
            monitor = next_mon

        return PipelineBlockOutput(
            master_buffer=master,
            monitor_buffer=monitor,
            audition_label=active_sel.get_display_label(),
            executed_nodes=ordered_nodes,
            audition_nodes=active_audition_nodes,
        )
