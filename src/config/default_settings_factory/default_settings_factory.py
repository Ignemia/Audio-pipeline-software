"""Single source of truth for factory-default node params, positions, and topology."""

from copy import deepcopy
from datetime import datetime, timezone
from typing import ClassVar

from src import AppMetadata
from src.common import NodeIdNormalizer
from src.config.canvas_layout_constants import CanvasLayoutConstants
from src.config.global_settings_model import GlobalSettingsModel
from src.config.node_position2_d import NodePosition2D
from src.config.node_settings_model import NodeSettingsModel
from src.config.settings_schema_constants import SettingsSchemaConstants
from src.config.ui_window_settings import UiWindowSettings
from src.config.user_settings_document import UserSettingsDocument
from src.dsp_core import DspBaseConstants, NodeConfigMode, NodeIds
from src.dsp_graph import AuditionSelection, GraphConstants, GraphEdge
from src.dsp_math import CurveType
from src.dsp_nodes.aec import AecDelayMode, AecParamKeys
from src.dsp_nodes.compressor import (
    CompressorConstants,
    CompressorDetectMode,
    CompressorParamKeys,
)
from src.dsp_nodes.default_node_catalog import DefaultNodeCatalog
from src.dsp_nodes.denoise import DenoiseParameterConfig
from src.dsp_nodes.eq import EqConstants, EqParamKeys
from src.dsp_nodes.gate import GateDetectMode, GateParamKeys
from src.dsp_nodes.highpass import HpfParamKeys, HpfSlopeOrder
from src.dsp_nodes.io_common import IoNodeConstants, IoNodeParamKeys
from src.dsp_nodes.limiter import LimiterConstants, LimiterParamKeys, LimiterReactionMode
from src.dsp_nodes.speech_gate import (
    FailPolicy,
    GateOutputMode,
    SpeechGateParamKeys,
    SpeechGatePresetId,
    VadBackendId,
)


class DefaultSettingsFactory:
    """Single source of truth for factory-default node params, positions, and topology."""

    DEFAULT_ACTIVE_NODE_IDS: ClassVar[tuple[str, ...]] = DefaultNodeCatalog.s_DefaultChainIds()

    DEFAULT_EDGE_CHAIN: ClassVar[tuple[tuple[str, str], ...]] = tuple(
        zip(DEFAULT_ACTIVE_NODE_IDS, DEFAULT_ACTIVE_NODE_IDS[1:], strict=False)
    )

    DEFAULT_NODE_PARAMS: ClassVar[dict[str, dict[str, object]]] = {
        NodeIds.INPUT: {
            IoNodeParamKeys.DEV: "",
            IoNodeParamKeys.TRIM: 0.0,
            IoNodeParamKeys.DC_BLOCK: True,
            IoNodeParamKeys.PHASE_INVERT: False,
            IoNodeParamKeys.GAIN_SMOOTH_MS: 5.0,
        },
        NodeIds.AEC: {
            AecParamKeys.CANCEL_SPEAKER_LOOP: True,
            AecParamKeys.REF_DEVICE: DspBaseConstants.DEFAULT_SPEAKER_ID,
            AecParamKeys.AEC_STRENGTH: 75,
            AecParamKeys.TAIL_MS: 128.0,
            AecParamKeys.DELAY_MODE: AecDelayMode.AUTO.value,
            AecParamKeys.MANUAL_DELAY_MS: 0.0,
            AecParamKeys.STEP_SIZE: 0.45,
            AecParamKeys.DTD_SENSITIVITY: 0.55,
            AecParamKeys.RES_DEPTH_DB: 18.0,
            AecParamKeys.GAIN_FLOOR_DB: -24.0,
            AecParamKeys.DEREVERB_ENABLED: False,
            AecParamKeys.DEREVERB_STRENGTH: 45,
            AecParamKeys.ROOM_RT60_MS: 450.0,
            AecParamKeys.EARLY_REFLECT_MS: 32.0,
            AecParamKeys.DIVERGENCE_GUARD: True,
        },
        NodeIds.ANC_INPUT: {
            "dev": "Realtek Audio (Rear Ambient Mic)",
            "trim": 0.0,
            "delayComp": 2.5,
            "phaseInvert": False,
        },
        NodeIds.ANC_FILTER: {
            "strength": 85,
            "depthDb": -18.0,
            "phaseAlign": 0.0,
            "leakProtect": 45,
            "filterBand": "Full Band (40 Hz - 8 kHz)",
            "filterOrder": "128 Taps (NLMS)",
            "muStep": 0.015,
        },
        NodeIds.GATE: {
            GateParamKeys.THRESH: -48.0,
            GateParamKeys.CLOSE_THRESH: -54.0,
            GateParamKeys.ATTACK: 2.0,
            GateParamKeys.HOLD: 150,
            GateParamKeys.RELEASE: 200,
            GateParamKeys.FLOOR: -40,
            GateParamKeys.DETECT_MODE: GateDetectMode.RMS.value,
            GateParamKeys.RMS_WINDOW_MS: 15.0,
            GateParamKeys.SIDECHAIN_ENABLED: True,
            GateParamKeys.SIDECHAIN_HPF_HZ: 250.0,
            GateParamKeys.SIDECHAIN_LPF_HZ: 4500.0,
            GateParamKeys.AUTO_FLOOR_MARGIN: True,
            GateParamKeys.LOOKAHEAD_MS: 20.0,
        },
        NodeIds.SPEECH_GATE: {
            SpeechGateParamKeys.PRESET: SpeechGatePresetId.CONVERSATION.value,
            SpeechGateParamKeys.SENSITIVITY: 50.0,
            SpeechGateParamKeys.GATE_MODE: GateOutputMode.GATE.value,
            SpeechGateParamKeys.FAIL_POLICY: FailPolicy.FAIL_OPEN.value,
            SpeechGateParamKeys.BACKEND: VadBackendId.SILERO_ONNX.value,
            SpeechGateParamKeys.ON_THRESH: 0.50,
            SpeechGateParamKeys.OFF_THRESH: 0.35,
            SpeechGateParamKeys.ONSET_MS: 40.0,
            SpeechGateParamKeys.HANGOVER_MS: 300.0,
            SpeechGateParamKeys.MIN_HOLD_MS: 150.0,
            SpeechGateParamKeys.SINGING_OPENS_GATE: False,
            SpeechGateParamKeys.PTT_RELEASE_ALIGN: True,
            SpeechGateParamKeys.LOOKAHEAD_MS: 120,
            SpeechGateParamKeys.ATTACK_MS: 5.0,
            SpeechGateParamKeys.RELEASE_MS: 40.0,
            SpeechGateParamKeys.SMOOTH_MS: 20.0,
            SpeechGateParamKeys.FLOOR_DB: -120.0,
            SpeechGateParamKeys.MIN_LEVEL_DB: -50.0,
            SpeechGateParamKeys.MODEL_PATH: "",
        },
        NodeIds.DENOISE: DenoiseParameterConfig().m_get_defaults(),
        NodeIds.HPF: {
            HpfParamKeys.CUTOFF: 85,
            HpfParamKeys.SLOPE: HpfSlopeOrder.ORDER_3.value,
            HpfParamKeys.Q_FACTOR: 0.707,
        },
        NodeIds.COMP: {
            CompressorParamKeys.THRESH: CompressorConstants.DEFAULT_THRESH_DB,
            CompressorParamKeys.RATIO: CompressorConstants.DEFAULT_RATIO,
            CompressorParamKeys.KNEE: CompressorConstants.DEFAULT_KNEE_DB,
            CompressorParamKeys.ATTACK: CompressorConstants.DEFAULT_ATTACK_MS,
            CompressorParamKeys.RELEASE: CompressorConstants.DEFAULT_RELEASE_MS,
            CompressorParamKeys.LOOKAHEAD: CompressorConstants.DEFAULT_LOOKAHEAD_MS,
            CompressorParamKeys.MAKEUP: CompressorConstants.DEFAULT_MAKEUP_DB,
            CompressorParamKeys.WHISPER_BOOST: CompressorConstants.DEFAULT_WHISPER_BOOST_DB,
            CompressorParamKeys.YELL_TAME: CompressorConstants.DEFAULT_YELL_TAME_PCT,
            CompressorParamKeys.TARGET_VOL: CompressorConstants.DEFAULT_TARGET_VOL_DB,
            CompressorParamKeys.DETECT_MODE: CompressorDetectMode.RMS.value,
            CompressorParamKeys.RMS_WINDOW_MS: CompressorConstants.DEFAULT_RMS_WINDOW_MS,
            CompressorParamKeys.SIDECHAIN_HPF_HZ: CompressorConstants.DEFAULT_SIDECHAIN_HPF_HZ,
            CompressorParamKeys.AUTO_RELEASE: CompressorConstants.DEFAULT_AUTO_RELEASE,
        },
        NodeIds.EQ: {
            EqParamKeys.BAND_COUNT: EqConstants.DEFAULT_BANDS,
            EqParamKeys.FREQUENCIES: list(EqConstants.DEFAULT_FREQUENCIES),
            EqParamKeys.GAINS: [0.0] * EqConstants.DEFAULT_BANDS,
            EqParamKeys.CURVE_TYPE: CurveType.PCHIP.value,
            EqParamKeys.SLOPES: [0.0] * EqConstants.DEFAULT_BANDS,
            EqParamKeys.SLOPE_MANUAL: [0] * EqConstants.DEFAULT_BANDS,
            EqParamKeys.LOCK_HORIZONTAL: True,
            EqParamKeys.LOCK_VERTICAL: False,
            EqParamKeys.OUT_GAIN: 0.0,
        },
        NodeIds.LIMITER: {
            LimiterParamKeys.CEILING: LimiterConstants.DEFAULT_CEILING_DB,
            LimiterParamKeys.RELEASE: LimiterConstants.DEFAULT_RELEASE_MS,
            LimiterParamKeys.LOOKAHEAD: LimiterConstants.DEFAULT_LOOKAHEAD_MS,
            LimiterParamKeys.HOLD_MS: LimiterConstants.DEFAULT_HOLD_MS,
            LimiterParamKeys.REACTION_MODE: LimiterReactionMode.FAST.value,
            LimiterParamKeys.TRUE_PEAK: LimiterConstants.DEFAULT_TRUE_PEAK,
            LimiterParamKeys.AUTO_RELEASE: LimiterConstants.DEFAULT_AUTO_RELEASE,
        },
        NodeIds.OUTPUT: {
            IoNodeParamKeys.DEST: IoNodeConstants.DEFAULT_OUTPUT_DEST,
            IoNodeParamKeys.GAIN: 0.0,
            IoNodeParamKeys.OUTPUT_CAP: 0.0,
            IoNodeParamKeys.GAIN_SMOOTH_MS: 5.0,
        },
    }

    @staticmethod
    def s_UtcNowIso() -> str:
        """Return current UTC ISO-8601 timestamp string."""
        try:
            return datetime.now(timezone.utc).isoformat()
        except Exception:
            return ""
        finally:
            pass

    @staticmethod
    def s_ToDomNodeId(raw_id: str) -> str:
        """Convert canonical node_id (e.g. 'anc_input') into DOM ID ('node-anc-input')."""
        try:
            norm = NodeIdNormalizer.s_Normalize(raw_id)
            hyphenated = norm.replace(
                NodeIdNormalizer.ID_SEPARATOR,
                NodeIdNormalizer.DOM_SEPARATOR,
            )
            return f"{NodeIdNormalizer.NODE_DOM_PREFIX}{hyphenated}"
        except Exception:
            return f"{NodeIdNormalizer.NODE_DOM_PREFIX}{raw_id}"
        finally:
            pass

    @staticmethod
    def s_CreateDefaultNodes() -> dict[str, NodeSettingsModel]:
        """Build all default NodeSettingsModel objects matching UI schema."""
        try:
            return {
                node_id: NodeSettingsModel(
                    node_id=node_id,
                    enabled=True,
                    mode=NodeConfigMode.BASIC,
                    active_preset=None,
                    params=deepcopy(params),
                )
                for node_id, params in DefaultSettingsFactory.DEFAULT_NODE_PARAMS.items()
            }
        except Exception as exc:
            raise RuntimeError("Failed to build the default nodes") from exc
        finally:
            pass

    @staticmethod
    def s_CreateDefaultActiveNodes() -> list[str]:
        """Return default active canvas node IDs."""
        try:
            return list(DefaultSettingsFactory.DEFAULT_ACTIVE_NODE_IDS)
        except Exception as exc:
            raise RuntimeError("Failed to list the default active nodes") from exc
        finally:
            pass

    @staticmethod
    def s_CreateDefaultEdges() -> list[GraphEdge]:
        """Return default linear GraphEdge objects."""
        try:
            return [
                GraphEdge(src, dst) for src, dst in DefaultSettingsFactory.DEFAULT_EDGE_CHAIN
            ]
        except Exception as exc:
            raise RuntimeError("Failed to build the default edges") from exc
        finally:
            pass

    @staticmethod
    def s_CreateDefaultPositions() -> dict[str, NodePosition2D]:
        """Return default 2D canvas positions for all nodes."""
        try:
            return {
                dom_id: NodePosition2D(x=place_x, y=place_y)
                for dom_id, (place_x, place_y) in (
                    CanvasLayoutConstants.DEFAULT_NODE_POSITIONS.items()
                )
            }
        except Exception as exc:
            raise RuntimeError("Failed to build the default card places") from exc
        finally:
            pass

    @staticmethod
    def s_CreateDefaultDocument() -> UserSettingsDocument:
        """Build complete factory-default UserSettingsDocument."""
        try:
            return UserSettingsDocument(
                schema_version=SettingsSchemaConstants.CURRENT_SCHEMA_VERSION,
                app_version=AppMetadata.VERSION,
                saved_at_iso=DefaultSettingsFactory.s_UtcNowIso(),
                global_settings=GlobalSettingsModel(),
                nodes=DefaultSettingsFactory.s_CreateDefaultNodes(),
                active_nodes=DefaultSettingsFactory.s_CreateDefaultActiveNodes(),
                edges=DefaultSettingsFactory.s_CreateDefaultEdges(),
                node_positions=DefaultSettingsFactory.s_CreateDefaultPositions(),
                audition=AuditionSelection.s_FromNodeIds([GraphConstants.OUTPUT_NODE_ID]),
                ui=UiWindowSettings(),
            )
        except Exception as exc:
            raise RuntimeError("Failed to construct factory-default UserSettingsDocument") from exc
        finally:
            pass
