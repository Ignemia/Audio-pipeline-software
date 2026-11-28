"""Dual-target audio pipeline evaluator with 4-mode Click-to-Audition and 5 ms cosine crossfade."""

from enum import Enum
import math
import numpy as np

from src.dsp.base import AudioNode, DspBaseConstants, ServiceResult, StatusCode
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
    LABEL_RAW_MIC: str = "Raw Mic (Unprocessed)"
    KEY_MODE: str = "mode"
    KEY_SELECTED_IDS: str = "selected_node_ids"
    KEY_LABEL: str = "label"
    PARAM_GAIN_DB: str = "trim"
    DB_DIVISOR: float = 20.0
    MSG_AUDITION_UPDATED: str = "Audition selection updated"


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
    def from_node_ids(cls, node_ids: list[str] | tuple[str, ...]) -> "AuditionSelection":
        """Construct canonical AuditionSelection from clicked or Shift-clicked node IDs."""
        cleaned = tuple(dict.fromkeys(nid.strip() for nid in node_ids if nid and nid.strip()))
        if not cleaned or GraphConstants.OUTPUT_NODE_ID in cleaned:
            return cls(
                mode=AuditionMode.MASTER_OUTPUT,
                selected_node_ids=(GraphConstants.OUTPUT_NODE_ID,),
            )
        if len(cleaned) == 1 and cleaned[0] == GraphConstants.INPUT_NODE_ID:
            return cls(
                mode=AuditionMode.RAW_INPUT,
                selected_node_ids=(GraphConstants.INPUT_NODE_ID,),
            )

        effect_ids = tuple(
            nid
            for nid in cleaned
            if nid not in (GraphConstants.INPUT_NODE_ID, GraphConstants.OUTPUT_NODE_ID)
        )
        if not effect_ids:
            return cls(
                mode=AuditionMode.RAW_INPUT,
                selected_node_ids=(GraphConstants.INPUT_NODE_ID,),
            )
        if len(effect_ids) == 1:
            return cls(mode=AuditionMode.SOLO_NODE, selected_node_ids=effect_ids)
        return cls(mode=AuditionMode.MULTI_SUBCHAIN, selected_node_ids=effect_ids)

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
            return AuditionConstants.LABEL_RAW_MIC
        if self._mode == AuditionMode.SOLO_NODE:
            return f"Solo ({self._selected_ids[0]})"
        joined = " + ".join(self._selected_ids)
        return f"Multi ({joined})"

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
    ) -> None:
        super().__init__(node_id=node_id, name=name, sample_rate=sample_rate)
        self._linear_gain: float = AuditionConstants.UNITY
        self.set_parameter(AuditionConstants.PARAM_GAIN_DB, default_gain_db)

    def set_parameter(self, param_name: str, value: object) -> ServiceResult[bool]:
        """Store parameter and update cached linear trim when gain/trim changes."""
        res = super().set_parameter(param_name, value)
        if param_name in (AuditionConstants.PARAM_GAIN_DB, "gain") and isinstance(value, (int, float)):
            self._linear_gain = float(10.0 ** (float(value) / AuditionConstants.DB_DIVISOR))
        return res

    def _process_core(self, audio_buffer: np.ndarray) -> np.ndarray:
        """Apply optional scalar trim or return clean float32 passthrough."""
        if self._linear_gain == AuditionConstants.UNITY:
            return audio_buffer
        return (audio_buffer * self._linear_gain).astype(np.float32, copy=False)


class PipelineBlockOutput:
    """Immutable dual-target DSP output produced for every processed audio block."""

    def __init__(
        self,
        master_buffer: np.ndarray,
        monitor_buffer: np.ndarray,
        audition_label: str,
        executed_nodes: tuple[AudioNode, ...],
    ) -> None:
        self._master_buffer: np.ndarray = master_buffer
        self._monitor_buffer: np.ndarray = monitor_buffer
        self._audition_label: str = audition_label
        self._executed_nodes: tuple[AudioNode, ...] = executed_nodes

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
        self._active_selection: AuditionSelection = AuditionSelection()
        self._prev_selection: AuditionSelection = AuditionSelection()
        self._scratch_monitor: np.ndarray = np.zeros(buffer_size, dtype=np.float32)
        self._scratch_silence: np.ndarray = np.zeros(buffer_size, dtype=np.float32)

    def get_graph(self) -> AudioGraphService:
        """Return underlying AudioGraphService."""
        return self._graph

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

    def _render_selection(
        self,
        raw_input: np.ndarray,
        master_output: np.ndarray,
        plan: CompiledExecutionPlan,
        selection: AuditionSelection,
    ) -> np.ndarray:
        """Render target monitor buffer for any of the 4 audition states."""
        mode = selection.get_mode()
        if mode == AuditionMode.MASTER_OUTPUT:
            return master_output
        if mode == AuditionMode.RAW_INPUT:
            return raw_input

        # SOLO_NODE or MULTI_SUBCHAIN: resolve nodes in graph topological order;
        # fall back to direct graph lookup if user soloed a temporarily disconnected node.
        selected_ids = selection.get_selected_ids()
        ordered_subchain = plan.get_subchain(selected_ids)
        if not ordered_subchain:
            fallback: list[AudioNode] = []
            for nid in selected_ids:
                res = self._graph.get_node(nid)
                node = res.get_data()
                if res.is_ok() and node is not None:
                    fallback.append(node)
            ordered_subchain = tuple(fallback)
        return self._evaluate_chain(raw_input, ordered_subchain)

    def process_block(self, raw_input: np.ndarray) -> PipelineBlockOutput:
        """Compute Master DAG output and crossfaded Monitor Audition output for one audio block."""
        n = int(raw_input.shape[0])
        self._ensure_scratch_capacity(n)

        plan = self._graph.get_active_plan()
        active_sel = self._active_selection
        ordered_nodes = plan.get_ordered_nodes()

        if plan.has_complete_path() and ordered_nodes:
            master = self._evaluate_chain(raw_input, ordered_nodes)
        else:
            master = self._scratch_silence[:n]

        next_mon = self._render_selection(raw_input, master, plan, active_sel)

        if self._crossfader.is_transitioning():
            prev_mon = self._render_selection(raw_input, master, plan, self._prev_selection)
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
        )


__all__ = [
    "AuditionMode",
    "AuditionConstants",
    "AuditionSelection",
    "CrossfadeMixer",
    "PassthroughAudioNode",
    "PipelineBlockOutput",
    "AudioPipelineService",
]
