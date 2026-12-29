"""Plays the selected nodes on the monitor: their clones, the switch and its crossfade."""

import threading
from collections.abc import Callable

import numpy as np

from src.dsp_core import AudioNode, DspLog, ServiceResult, StatusCode
from src.dsp_graph.audition_constants import AuditionConstants
from src.dsp_graph.audition_selection import AuditionSelection
from src.dsp_graph.audition_shadow_pool import AuditionShadowPool
from src.dsp_graph.chain_executor import ChainExecutor
from src.dsp_graph.compiled_execution_plan import CompiledExecutionPlan
from src.dsp_graph.enums import AuditionMode
from src.dsp_graph.graph_constants import GraphConstants
from src.dsp_graph.i_node_graph_view import INodeGraphView
from src.dsp_graph.shadow_clone_table import ShadowCloneTable
from src.dsp_math import FadeCurve, ParametricCrossfader, ScratchBuffer


class AuditionRenderer:
    """The master chain never waits for it: a selection it cannot play sounds like the master."""

    def __init__(
        self, graph_service: INodeGraphView, sample_rate: int, buffer_size: int
    ) -> None:
        """Start on the master output, without clones."""
        try:
            self.__m_graph: INodeGraphView = graph_service
            self.__m_crossfader: ParametricCrossfader = ParametricCrossfader(
                sample_rate,
                AuditionConstants.CROSSFADE_MS,
                buffer_size,
                FadeCurve.RAISED_COSINE,
                sample_type=np.float32,  # as both sounds: no conversion buffer per block
            )
            self.__m_shadow_pool: AuditionShadowPool = AuditionShadowPool()
            self.__m_active_selection: AuditionSelection = AuditionSelection()
            self.__m_prev_selection: AuditionSelection = AuditionSelection()
            self.__m_heard_nodes: tuple[AudioNode, ...] = ()
            self.__m_is_master_heard: bool = True
            self.__m_switch_lock: threading.Lock = threading.Lock()  # control threads only
            self.__m_scratch_monitor: np.ndarray = np.zeros(buffer_size, dtype=np.float32)
        except Exception as exc:
            raise RuntimeError("Failed to initialize AuditionRenderer") from exc
        finally:
            pass

    def m_get_shadow_pool(self) -> AuditionShadowPool:
        """Return the clones of the selected nodes."""
        try:
            return self.__m_shadow_pool
        except Exception as exc:
            raise RuntimeError("Shadow pool unavailable") from exc
        finally:
            pass

    def m_get_selection(self) -> AuditionSelection:
        """Return currently active AuditionSelection."""
        try:
            return self.__m_active_selection
        except Exception:
            return AuditionSelection()
        finally:
            pass

    def m_get_heard_nodes(self) -> tuple[AudioNode, ...]:
        """Return the clones that played the last block (none for the master output)."""
        try:
            return self.__m_heard_nodes
        except Exception:
            return ()
        finally:
            pass

    def m_is_master_heard(self) -> bool:
        """Return True when the last block was the master output, also as a stand-in."""
        try:
            return self.__m_is_master_heard
        except Exception:
            return True
        finally:
            pass

    def m_switch(
        self,
        selection: AuditionSelection,
        run_on_dsp_thread: Callable[[Callable[[], ServiceResult[bool]]], ServiceResult[bool]],
    ) -> ServiceResult[bool]:
        """Control thread: get the clones of the new selection ready, then switch.

        Building one can load a model; until then the monitor keeps what it plays and the master
        chain never waits. One request at a time: each prepares for what the last one left.
        """
        try:
            if selection is None:
                return ServiceResult.s_Err(
                    AuditionConstants.MSG_INVALID_AUDITION_MODE,
                    code=StatusCode.INVALID_PARAMETER,
                    data=False,
                )
            with self.__m_switch_lock:
                if not self.__m_prepare_clones(selection):
                    return ServiceResult.s_Err(
                        AuditionConstants.MSG_AUDITION_NOT_READY, StatusCode.ERROR, False
                    )
                return run_on_dsp_thread(lambda: self.m_set_selection(selection))
        except Exception as exc:
            DspLog.s_Error(AuditionConstants.MSG_AUDITION_FAILED, exc=exc)
            return ServiceResult.s_Err(AuditionConstants.MSG_AUDITION_FAILED, data=False)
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
            table = self.__m_shadow_pool.m_get_outgoing()  # current after the switch
            return table.m_prepare_clones(incoming, playing=fading)
        except Exception as exc:
            DspLog.s_Error(GraphConstants.MSG_PREVIEW_NOT_PREPARED, exc=exc)
            return False
        finally:
            pass

    def m_set_selection(self, selection: AuditionSelection) -> ServiceResult[bool]:
        """DSP thread: switch audition target and arm a CROSSFADE_MS crossfade if target changed.

        The clones heard until now play the fade-out, so the sound goes on without a jump.
        """
        try:
            if selection == self.__m_active_selection:
                return ServiceResult.s_Ok(True, AuditionConstants.MSG_AUDITION_UPDATED)
            self.__m_prev_selection = self.__m_active_selection
            self.__m_active_selection = selection
            self.__m_shadow_pool.m_swap_tables()
            self.__m_heard_nodes = ()  # the next block lists the new clones
            self.__m_crossfader.m_start()
            return ServiceResult.s_Ok(True, AuditionConstants.MSG_AUDITION_UPDATED)
        except Exception as exc:
            DspLog.s_Error(AuditionConstants.MSG_AUDITION_FAILED, exc=exc)
            return ServiceResult.s_Err(AuditionConstants.MSG_AUDITION_FAILED, data=False)
        finally:
            pass

    def m_configure_rate(self, sample_rate: int) -> bool:
        """Audio starts: fade at the new rate and start every clone clean."""
        try:
            self.__m_crossfader.m_configure(sample_rate, AuditionConstants.CROSSFADE_MS)
            return self.__m_shadow_pool.m_reset_all()
        except Exception:
            return False
        finally:
            pass

    def m_begin_block(self, sample_count: int) -> bool:
        """DSP thread: get the buffer and the clones ready for the next block."""
        try:
            self.__m_scratch_monitor = ScratchBuffer.s_Ensure(
                self.__m_scratch_monitor, sample_count
            )
            self.__m_shadow_pool.m_begin_block()
            return True
        except Exception as exc:
            raise RuntimeError("AuditionRenderer.m_begin_block failed") from exc
        finally:
            pass

    def m_render(
        self,
        raw_input: np.ndarray,
        master_output: np.ndarray,
        plan: CompiledExecutionPlan,
        far_end_reference: np.ndarray,
        ref_has_signal: bool,
    ) -> tuple[np.ndarray, str]:
        """DSP thread: return the monitor sound of one block and the name of what is heard."""
        try:
            selection = self.__m_active_selection
            monitor, heard_clones = self.__m_render_selection(
                raw_input,
                master_output,
                plan,
                selection,
                self.__m_shadow_pool.m_get_current(),
                far_end_reference,
                ref_has_signal,
            )
            self.__m_heard_nodes = heard_clones or ()
            is_master_wanted = selection.m_mode == AuditionMode.MASTER_OUTPUT
            self.__m_is_master_heard = is_master_wanted or heard_clones is None
            heard = selection if heard_clones is not None else AuditionSelection()  # the master
            if self.__m_crossfader.m_is_active():
                fading, _ = self.__m_render_selection(
                    raw_input,
                    master_output,
                    plan,
                    self.__m_prev_selection,
                    self.__m_shadow_pool.m_get_outgoing(),
                    far_end_reference,
                    ref_has_signal,
                )
                sample_count = int(raw_input.shape[0])
                blended = self.__m_scratch_monitor[:sample_count]  # every consumer copies it now
                self.__m_crossfader.m_blend_into(fading, monitor, blended, sample_count)
                monitor = blended
            return monitor, heard.m_get_display_label()
        except Exception as exc:
            raise RuntimeError("AuditionRenderer.m_render failed") from exc
        finally:
            pass

    def __m_render_selection(
        self,
        raw_input: np.ndarray,
        master_output: np.ndarray,
        plan: CompiledExecutionPlan,
        selection: AuditionSelection,
        clones: ShadowCloneTable,
        far_end_reference: np.ndarray,
        ref_has_signal: bool,
    ) -> tuple[np.ndarray, tuple[AudioNode, ...] | None]:
        """Return (monitor buffer, shadow chain) for the selected audition mode.

        Output mode returns the master sound and an empty chain; the other modes run on
        isolated shadow clones. Without them it is the master sound and None.
        """
        try:
            if selection.m_mode == AuditionMode.MASTER_OUTPUT:
                return master_output, ()
            primaries = self.__m_resolve_audition_chain(plan, selection)
            shadow_chain = clones.m_resolve_chain(primaries)
            if shadow_chain is None:
                return master_output, None
            ChainExecutor.s_BindReference(shadow_chain, far_end_reference, ref_has_signal)
            return ChainExecutor.s_Run(raw_input, shadow_chain), shadow_chain
        except Exception as exc:
            DspLog.s_RtException(GraphConstants.LOG_SLOT, exc)
            return master_output, None
        finally:
            pass

    def __m_resolve_audition_chain(
        self, plan: CompiledExecutionPlan, selection: AuditionSelection
    ) -> tuple[AudioNode, ...]:
        """Return the graph nodes whose clones a selection plays, in order (master: none)."""
        try:
            mode = selection.m_mode
            if mode == AuditionMode.MASTER_OUTPUT:
                return ()
            selected_ids = selection.m_selected_ids
            targets: tuple[AudioNode, ...] = ()
            if mode != AuditionMode.MIC_INPUT:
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
