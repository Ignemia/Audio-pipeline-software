"""Dual-target audio pipeline evaluator with 4-mode Click-to-Audition and 5 ms cosine crossfade."""

from enum import Enum
import math
import numpy as np

from src.dsp.base import (
    AudioNode,
    DspBaseConstants,
    IReferenceAwareNode,
    NodeImplementationStatus,
    ServiceResult,
    StatusCode,
)
from src.dsp.graph import AudioGraphService, CompiledExecutionPlan, GraphConstants


class AuditionMode(Enum):
    """Four interactive audition states matching canvas node selection."""

    MASTER_OUTPUT = "output"
    RAW_INPUT = "input"
    SOLO_NODE = "solo"
    MULTI_SUBCHAIN = "multi"


class AuditionConstants:
    """Crossfade window duration, display labels, and JSON keys."""

    CROSSFADE_MS: float = 5.0
    MIN_CROSSFADE_SAMPLES: int = 16
    MS_PER_SEC: float = 1000.0
    HALF: float = 0.5
    UNITY: float = 1.0
    ZERO_FLOAT: float = 0.0
    LABEL_MASTER: str = "Master Output"
    LABEL_INPUT_NODE: str = "Mic Input"
    LABEL_RAW_MIC: str = "Mic Input"
    LABEL_RAW_BYPASS: str = "Raw Bypass (No Nodes)"
    KEY_MODE: str = "mode"
    KEY_SELECTED_IDS: str = "selected_node_ids"
    KEY_LABEL: str = "label"
    PARAM_GAIN_DB: str = "trim"
    PARAM_GAIN_ALT: str = "gain"
    PARAM_GAIN_LEGACY: str = "gain_db"
    PARAM_OUTPUT_CAP_DB: str = "outputCap"
    PARAM_PHASE_INVERT: str = "phaseInvert"
    MIN_GAIN_DB: float = -48.0
    MAX_GAIN_DB: float = 48.0
    MIN_OUTPUT_CAP_DB: float = -36.0
    MAX_OUTPUT_CAP_DB: float = 0.0
    DEFAULT_OUTPUT_CAP_DB: float = 0.0
    PHASE_INVERT_SIGN: float = -1.0
    MIN_MULTI_NODES: int = 2
    DB_DIVISOR: float = 20.0
    MSG_AUDITION_UPDATED: str = "Audition selection updated"
    MSG_INVALID_AUDITION_MODE: str = "Invalid audition mode; expected one of: output, input, solo, multi"
    MSG_INVALID_GAIN: str = "Gain/trim parameter must be a finite number in [-48.0, 48.0] dB"
    MSG_INVALID_OUTPUT_CAP: str = "Output volume cap must be a finite number in [-36.0, 0.0] dBFS"
    MSG_INVALID_BOOL: str = "Boolean flag expected"


class AuditionSelection:
    """Immutable descriptor of the user's currently selected audition target(s)."""

    def __init__(
        self,
        mode: AuditionMode = AuditionMode.MASTER_OUTPUT,
        selected_node_ids: tuple[str, ...] = (GraphConstants.OUTPUT_NODE_ID,),
    ) -> None:
        self._mode: AuditionMode = mode
        self._selected_ids: tuple[str, ...] = selected_node_ids

    @classmethod
    def try_parse_mode(cls, raw: object) -> AuditionMode | None:
        """Parse an optional explicit audition mode string into AuditionMode."""
        if not isinstance(raw, str):
            return None
        cleaned = raw.strip().lower()
        for member in AuditionMode:
            if member.value == cleaned:
                return member
        return None

    @classmethod
    def from_node_ids(
        cls,
        node_ids: list[str] | tuple[str, ...],
        explicit_mode: AuditionMode | None = None,
    ) -> "AuditionSelection":
        """Construct canonical AuditionSelection from single-popup, Shift-clicked, or strict multi node IDs."""
        cleaned = tuple(dict.fromkeys(nid.strip() for nid in node_ids if nid and nid.strip()))
        if explicit_mode == AuditionMode.MULTI_SUBCHAIN:
            return cls(mode=AuditionMode.MULTI_SUBCHAIN, selected_node_ids=cleaned)
        if not cleaned or cleaned == (GraphConstants.OUTPUT_NODE_ID,):
            return cls(
                mode=AuditionMode.MASTER_OUTPUT,
                selected_node_ids=(GraphConstants.OUTPUT_NODE_ID,),
            )
        if cleaned == (GraphConstants.INPUT_NODE_ID,):
            return cls(
                mode=AuditionMode.RAW_INPUT,
                selected_node_ids=(GraphConstants.INPUT_NODE_ID,),
            )
        if len(cleaned) == 1:
            return cls(mode=AuditionMode.SOLO_NODE, selected_node_ids=cleaned)
        return cls(mode=AuditionMode.MULTI_SUBCHAIN, selected_node_ids=cleaned)

    def get_mode(self) -> AuditionMode:
        """Return active audition mode enum."""
        return self._mode

    def get_selected_ids(self) -> tuple[str, ...]:
        """Return tuple of selected node IDs."""
        return self._selected_ids

    def get_display_label(self) -> str:
        """Return human-readable monitoring label for top bar and recording manifests."""
        if self._mode == AuditionMode.MASTER_OUTPUT:
            return AuditionConstants.LABEL_MASTER
        if self._mode == AuditionMode.RAW_INPUT:
            return AuditionConstants.LABEL_INPUT_NODE
        if self._mode == AuditionMode.SOLO_NODE:
            return f"Solo ({GraphConstants.INPUT_NODE_ID} -> {self._selected_ids[0]})"
        if not self._selected_ids:
            return AuditionConstants.LABEL_RAW_BYPASS
        joined = " -> ".join(self._selected_ids)
        return f"Chain ({joined})"

    def to_dict(self) -> dict[str, object]:
        """Serialize selection for REST API responses."""
        return {
            AuditionConstants.KEY_MODE: self._mode.value,
            AuditionConstants.KEY_SELECTED_IDS: list(self._selected_ids),
            AuditionConstants.KEY_LABEL: self.get_display_label(),
        }

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, AuditionSelection):
            return False
        return self._mode == other._mode and self._selected_ids == other._selected_ids


class CrossfadeMixer:
    """Pre-allocated 5 ms raised-cosine crossfader preventing clicks across audition switches."""

    def __init__(
        self,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        crossfade_ms: float = AuditionConstants.CROSSFADE_MS,
    ) -> None:
        self._crossfade_ms: float = max(0.5, crossfade_ms)
        self._fade_len: int = AuditionConstants.MIN_CROSSFADE_SAMPLES
        self._weights: np.ndarray = np.zeros(self._fade_len, dtype=np.float32)
        self._cursor: int = 0
        self._active: bool = False
        self.configure(sample_rate=sample_rate)

    def configure(self, sample_rate: int) -> bool:
        """Pre-compute raised-cosine fade LUT for sample_rate (240 samples @ 48 kHz)."""
        computed = int(round((self._crossfade_ms / AuditionConstants.MS_PER_SEC) * float(sample_rate)))
        self._fade_len = max(AuditionConstants.MIN_CROSSFADE_SAMPLES, computed)
        indices = np.arange(self._fade_len, dtype=np.float64)
        denom = float(max(1, self._fade_len - 1))
        lut = AuditionConstants.HALF * (AuditionConstants.UNITY - np.cos(math.pi * indices / denom))
        self._weights = lut.astype(np.float32)
        self._cursor = 0
        self._active = False
        return True

    def get_fade_length(self) -> int:
        """Return crossfade length in samples."""
        return self._fade_len

    def is_transitioning(self) -> bool:
        """Return True while an active crossfade transition is in progress."""
        return self._active

    def trigger_transition(self) -> bool:
        """Arm a fresh raised-cosine fade starting at sample 0."""
        self._cursor = 0
        self._active = True
        return True

    def blend(
        self,
        prev_buffer: np.ndarray,
        next_buffer: np.ndarray,
        out_buffer: np.ndarray,
    ) -> bool:
        """Blend prev_buffer into next_buffer across multi-block boundaries into out_buffer."""
        n = int(next_buffer.shape[0])
        if not self._active or self._cursor >= self._fade_len:
            out_buffer[:n] = next_buffer
            self._active = False
            return False

        remaining = self._fade_len - self._cursor
        blend_n = n if n <= remaining else remaining
        w = self._weights[self._cursor : self._cursor + blend_n]
        out_buffer[:blend_n] = (AuditionConstants.UNITY - w) * prev_buffer[:blend_n] + w * next_buffer[:blend_n]

        if blend_n < n:
            out_buffer[blend_n:n] = next_buffer[blend_n:n]

        self._cursor += blend_n
        if self._cursor >= self._fade_len:
            self._active = False
        return True

    def reset(self) -> bool:
        """Cancel any active transition."""
        self._cursor = 0
        self._active = False
        return True


class PassthroughAudioNode(AudioNode):
    """Unity/trim passthrough DSP placeholder node used during Phase 2 before Phase 3/4 kernels."""

    def __init__(
        self,
        node_id: str,
        name: str,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        default_gain_db: float = AuditionConstants.ZERO_FLOAT,
        implementation_status: NodeImplementationStatus = NodeImplementationStatus.PASSTHROUGH_STUB,
    ) -> None:
        super().__init__(
            node_id=node_id,
            name=name,
            sample_rate=sample_rate,
            implementation_status=implementation_status,
        )
        self._linear_gain: float = AuditionConstants.UNITY
        self._cap_enabled: bool = node_id == GraphConstants.OUTPUT_NODE_ID
        self._cap_linear: float = AuditionConstants.UNITY
        self._phase_invert: bool = False
        gain_key = (
            AuditionConstants.PARAM_GAIN_ALT
            if node_id == GraphConstants.OUTPUT_NODE_ID
            else AuditionConstants.PARAM_GAIN_DB
        )
        self.set_parameter(gain_key, default_gain_db)
        if self._cap_enabled:
            self.set_parameter(
                AuditionConstants.PARAM_OUTPUT_CAP_DB,
                AuditionConstants.DEFAULT_OUTPUT_CAP_DB,
            )

    def clear_parameters(self) -> bool:
        """Reset cached gain, cap, and polarity fields alongside parameter dictionary."""
        self._linear_gain = AuditionConstants.UNITY
        self._cap_enabled = self._node_id == GraphConstants.OUTPUT_NODE_ID
        self._cap_linear = AuditionConstants.UNITY
        self._phase_invert = False
        return super().clear_parameters()

    def set_parameter(self, param_name: str, value: object) -> ServiceResult[bool]:
        """Validate numeric gain/trim, output cap, and polarity flags cleanly."""
        gain_keys = (
            AuditionConstants.PARAM_GAIN_DB,
            AuditionConstants.PARAM_GAIN_ALT,
            AuditionConstants.PARAM_GAIN_LEGACY,
        )
        if param_name in gain_keys:
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not math.isfinite(float(value))
            ):
                return ServiceResult.err(
                    AuditionConstants.MSG_INVALID_GAIN,
                    code=StatusCode.INVALID_PARAMETER,
                    data=False,
                )
            numeric = float(value)
            if (
                numeric < AuditionConstants.MIN_GAIN_DB
                or numeric > AuditionConstants.MAX_GAIN_DB
            ):
                return ServiceResult.err(
                    AuditionConstants.MSG_INVALID_GAIN,
                    code=StatusCode.INVALID_PARAMETER,
                    data=False,
                )
            # Keep only the active gain key so competing aliases cannot overwrite on sync_from
            for alias in gain_keys:
                if alias != param_name:
                    self._parameters.pop(alias, None)
            res = super().set_parameter(param_name, numeric)
            self._linear_gain = float(10.0 ** (numeric / AuditionConstants.DB_DIVISOR))
            return res

        if param_name == AuditionConstants.PARAM_OUTPUT_CAP_DB:
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not math.isfinite(float(value))
            ):
                return ServiceResult.err(
                    AuditionConstants.MSG_INVALID_OUTPUT_CAP,
                    code=StatusCode.INVALID_PARAMETER,
                    data=False,
                )
            cap_db = float(value)
            if (
                cap_db < AuditionConstants.MIN_OUTPUT_CAP_DB
                or cap_db > AuditionConstants.MAX_OUTPUT_CAP_DB
            ):
                return ServiceResult.err(
                    AuditionConstants.MSG_INVALID_OUTPUT_CAP,
                    code=StatusCode.INVALID_PARAMETER,
                    data=False,
                )
            self._cap_enabled = True
            self._cap_linear = float(10.0 ** (cap_db / AuditionConstants.DB_DIVISOR))
            return super().set_parameter(param_name, cap_db)

        if param_name == AuditionConstants.PARAM_PHASE_INVERT:
            if not isinstance(value, bool):
                return ServiceResult.err(
                    AuditionConstants.MSG_INVALID_BOOL,
                    code=StatusCode.INVALID_PARAMETER,
                    data=False,
                )
            self._phase_invert = value
            return super().set_parameter(param_name, value)

        return super().set_parameter(param_name, value)

    def create_audition_clone(self) -> AudioNode:
        """Create a lightweight independent clone preserving gain/cap/phase/enabled/mode."""
        clone = PassthroughAudioNode(
            node_id=self._node_id,
            name=self._name,
            sample_rate=self._sample_rate,
            default_gain_db=AuditionConstants.ZERO_FLOAT,
            implementation_status=self._implementation_status,
        )
        clone.sync_from(self)
        return clone

    def _process_core(self, audio_buffer: np.ndarray) -> np.ndarray:
        """Apply scalar trim/gain, polarity inversion, and optional hard output cap."""
        signal = audio_buffer
        if self._linear_gain != AuditionConstants.UNITY:
            signal = (signal * self._linear_gain).astype(np.float32, copy=False)
        if self._phase_invert:
            signal = (signal * AuditionConstants.PHASE_INVERT_SIGN).astype(np.float32, copy=False)
        if self._cap_enabled:
            signal = np.clip(signal, -self._cap_linear, self._cap_linear).astype(
                np.float32, copy=False
            )
        return signal


class ShadowSlot:
    """Tracks one isolated audition shadow AudioNode and its synced parameter version."""

    def __init__(self, node: AudioNode, synced_version: int) -> None:
        self._node: AudioNode = node
        self._synced_version: int = synced_version

    def get_node(self) -> AudioNode:
        """Return isolated shadow AudioNode instance."""
        return self._node

    def get_synced_version(self) -> int:
        """Return last synchronized primary parameter version."""
        return self._synced_version

    def set_synced_version(self, version: int) -> bool:
        """Record synchronized parameter version."""
        self._synced_version = version
        return True


class AuditionShadowPool:
    """Maintains isolated stateful shadow clones for active and crossfade audition slots."""

    def __init__(self) -> None:
        self._active_clones: dict[str, ShadowSlot] = {}
        self._prev_clones: dict[str, ShadowSlot] = {}

    def resolve_shadow_node(self, primary: AudioNode, is_previous: bool = False) -> AudioNode:
        """Return an isolated shadow clone synced via O(1) _param_version check."""
        pool = self._prev_clones if is_previous else self._active_clones
        node_id = primary.get_node_id()
        target_version = primary.get_param_version()
        slot = pool.get(node_id)
        if slot is None:
            clone = primary.create_audition_clone()
            pool[node_id] = ShadowSlot(node=clone, synced_version=target_version)
            return clone
        if slot.get_synced_version() != target_version:
            slot.get_node().sync_from(primary)
            slot.set_synced_version(target_version)
        return slot.get_node()

    def reset_all(self) -> bool:
        """Reset DSP state across all pooled shadow clones."""
        for slot in self._active_clones.values():
            slot.get_node().reset()
        for slot in self._prev_clones.values():
            slot.get_node().reset()
        return True

    def clear(self) -> bool:
        """Drop all cached shadow clones (forces fresh clone creation on next audition)."""
        self._active_clones.clear()
        self._prev_clones.clear()
        return True


class PipelineBlockOutput:
    """Immutable dual-target DSP output produced for every processed audio block."""

    def __init__(
        self,
        master_buffer: np.ndarray,
        monitor_buffer: np.ndarray,
        audition_label: str,
        executed_nodes: tuple[AudioNode, ...],
        audition_nodes: tuple[AudioNode, ...] = (),
    ) -> None:
        self._master_buffer: np.ndarray = master_buffer
        self._monitor_buffer: np.ndarray = monitor_buffer
        self._audition_label: str = audition_label
        self._executed_nodes: tuple[AudioNode, ...] = executed_nodes
        self._audition_nodes: tuple[AudioNode, ...] = audition_nodes

    def get_master_buffer(self) -> np.ndarray:
        """Return full DAG processed master audio buffer."""
        return self._master_buffer

    def get_monitor_buffer(self) -> np.ndarray:
        """Return auditioned monitor buffer (crossfaded when switching selection)."""
        return self._monitor_buffer

    def get_audition_label(self) -> str:
        """Return display label of active audition target."""
        return self._audition_label

    def get_executed_nodes(self) -> tuple[AudioNode, ...]:
        """Return tuple of nodes executed during the master chain."""
        return self._executed_nodes

    def get_audition_nodes(self) -> tuple[AudioNode, ...]:
        """Return tuple of isolated shadow nodes executed for Solo/Multi audition."""
        return self._audition_nodes


class AudioPipelineService:
    """Evaluates Master DAG chain and dynamic 4-mode Audition monitor output with 5 ms crossfade."""

    def __init__(
        self,
        graph_service: AudioGraphService,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        buffer_size: int = DspBaseConstants.DEFAULT_BUFFER_SIZE,
    ) -> None:
        self._graph: AudioGraphService = graph_service
        self._sample_rate: int = sample_rate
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

    def reset_all_nodes(self) -> bool:
        """Reset all primary graph nodes and isolated audition shadow clones."""
        for node in self._graph.list_nodes():
            node.reset()
        self._shadow_pool.reset_all()
        return True

    def get_audition_selection(self) -> AuditionSelection:
        """Return currently active AuditionSelection."""
        return self._active_selection

    def set_audition_selection(self, selection: AuditionSelection) -> ServiceResult[bool]:
        """Switch audition target and arm a 5 ms raised-cosine crossfade if target changed."""
        if selection == self._active_selection:
            return ServiceResult.ok(True, AuditionConstants.MSG_AUDITION_UPDATED)
        self._prev_selection = self._active_selection
        self._active_selection = selection
        self._crossfader.trigger_transition()
        return ServiceResult.ok(True, AuditionConstants.MSG_AUDITION_UPDATED)

    def update_sample_rate(self, sample_rate: int) -> ServiceResult[bool]:
        """Propagate new sample rate to crossfader and every registered node."""
        if (
            sample_rate < DspBaseConstants.MIN_SAMPLE_RATE
            or sample_rate > DspBaseConstants.MAX_SAMPLE_RATE
        ):
            return ServiceResult.err(
                f"Invalid sample rate: {sample_rate}",
                code=StatusCode.INVALID_PARAMETER,
                data=False,
            )
        self._sample_rate = sample_rate
        self._crossfader.configure(sample_rate=sample_rate)
        for node in self._graph.get_all_nodes():
            node.set_sample_rate(sample_rate)
        return ServiceResult.ok(True, "Pipeline sample rate updated")

    def reset_all_nodes(self) -> bool:
        """Reset all registered nodes and crossfade state."""
        self._crossfader.reset()
        for node in self._graph.get_all_nodes():
            node.reset()
        return True

    def _ensure_scratch_capacity(self, block_len: int) -> bool:
        """Resize pre-allocated scratch buffers only if block size grows."""
        if self._scratch_monitor.shape[0] < block_len:
            self._scratch_monitor = np.zeros(block_len, dtype=np.float32)
            self._scratch_silence = np.zeros(block_len, dtype=np.float32)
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
                node.set_reference_buffer(effective_ref, effective_sig)
                bound = True
        return bound

    def _evaluate_chain(
        self,
        raw_input: np.ndarray,
        nodes: tuple[AudioNode, ...],
    ) -> np.ndarray:
        """Run an ordered tuple of AudioNodes sequentially starting from raw_input."""
        signal = raw_input
        for node in nodes:
            signal = node.process(signal)
        return signal

    def _resolve_ordered_subchain(
        self,
        plan: CompiledExecutionPlan,
        selected_ids: tuple[str, ...],
    ) -> tuple[AudioNode, ...]:
        """Collect only selected nodes ordered by graph connections, appending off-path selections."""
        ordered_subchain = list(plan.get_subchain(selected_ids))
        seen_ids = {node.get_node_id() for node in ordered_subchain}
        for nid in selected_ids:
            if nid in seen_ids:
                continue
            res = self._graph.get_node(nid)
            node = res.get_data()
            if res.is_ok() and node is not None:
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
            in_node = in_res.get_data()
            if in_res.is_err() or in_node is None:
                return raw_input, ()
            shadow_in = self._shadow_pool.resolve_shadow_node(in_node, is_previous=is_previous)
            self._inject_reference((shadow_in,), far_end_reference, ref_has_signal, n)
            return self._evaluate_chain(raw_input, (shadow_in,)), (shadow_in,)

        selected_ids = selection.get_selected_ids()
        if mode == AuditionMode.SOLO_NODE:
            # Solo non-output node: evaluate direct input -> target node (skipping intermediate nodes)
            targets = self._resolve_ordered_subchain(plan, selected_ids)
            chain_nodes: list[AudioNode] = []
            if GraphConstants.INPUT_NODE_ID not in selected_ids:
                in_res = self._graph.get_node(GraphConstants.INPUT_NODE_ID)
                in_node = in_res.get_data()
                if in_res.is_ok() and in_node is not None:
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


__all__ = [
    "AuditionMode",
    "AuditionConstants",
    "AuditionSelection",
    "CrossfadeMixer",
    "PassthroughAudioNode",
    "ShadowSlot",
    "AuditionShadowPool",
    "PipelineBlockOutput",
    "AudioPipelineService",
]
