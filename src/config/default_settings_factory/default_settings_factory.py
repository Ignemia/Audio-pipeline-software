"""Single source of truth for factory-default node params, positions, and topology."""

from copy import deepcopy
from typing import ClassVar

from src import AppMetadata
from src.common import NodeIdNormalizer, UtcClock
from src.config.canvas_layout_constants import CanvasLayoutConstants
from src.config.global_settings_model import GlobalSettingsModel
from src.config.node_position2_d import NodePosition2D
from src.config.node_settings_model import NodeSettingsModel
from src.config.settings_node_rules import SettingsNodeRules
from src.config.settings_schema_constants import SettingsSchemaConstants
from src.config.ui_window_settings import UiWindowSettings
from src.config.user_settings_document import UserSettingsDocument
from src.dsp_core import DspBaseConstants, NodeConfigMode, NodeIds
from src.dsp_graph import AuditionSelection, GraphConstants, GraphEdge
from src.dsp_math import LevelDetectMode
from src.dsp_nodes.aec import AecConstants, AecDelayMode, AecParamKeys
from src.dsp_nodes.compressor import (
    CompressorConstants,
    CompressorParamKeys,
)
from src.dsp_nodes.default_node_catalog import DefaultNodeCatalog
from src.dsp_nodes.gate import GateConstants, GateParamKeys
from src.dsp_nodes.highpass import HpfConstants, HpfParamKeys, HpfSlopeOrder
from src.dsp_nodes.io_common import IoNodeConstants, IoNodeParamKeys
from src.dsp_nodes.limiter import LimiterConstants, LimiterParamKeys, LimiterReactionMode


class DefaultSettingsFactory:
    """Single source of truth for factory-default node params, positions, and topology."""

    DEFAULT_ACTIVE_NODE_IDS: ClassVar[tuple[str, ...]] = DefaultNodeCatalog.s_DefaultChainIds()

    DEFAULT_EDGE_CHAIN: ClassVar[tuple[tuple[str, str], ...]] = tuple(
        zip(DEFAULT_ACTIVE_NODE_IDS, DEFAULT_ACTIVE_NODE_IDS[1:], strict=False)
    )

    # int() keeps the whole numbers of a new settings file whole.
    DEFAULT_NODE_PARAMS: ClassVar[dict[str, dict[str, object]]] = {
        NodeIds.INPUT: {
            IoNodeParamKeys.DEV: "",
            IoNodeParamKeys.TRIM: 0.0,
            IoNodeParamKeys.DC_BLOCK: True,
            IoNodeParamKeys.PHASE_INVERT: False,
            IoNodeParamKeys.GAIN_SMOOTH_MS: IoNodeConstants.DEFAULT_SMOOTH_MS,
        },
        NodeIds.AEC: {
            AecParamKeys.CANCEL_SPEAKER_LOOP: True,
            AecParamKeys.REF_DEVICE: DspBaseConstants.DEFAULT_SPEAKER_ID,
            AecParamKeys.AEC_STRENGTH: int(AecConstants.DEFAULT_AEC_STRENGTH),
            AecParamKeys.TAIL_MS: AecConstants.DEFAULT_TAIL_MS,
            AecParamKeys.DELAY_MODE: AecDelayMode.AUTO.value,
            AecParamKeys.MANUAL_DELAY_MS: 0.0,
            AecParamKeys.STEP_SIZE: AecConstants.DEFAULT_STEP_SIZE,
            AecParamKeys.DTD_SENSITIVITY: AecConstants.DEFAULT_DTD_SENS,
            AecParamKeys.RES_DEPTH_DB: AecConstants.DEFAULT_RES_DEPTH_DB,
            AecParamKeys.GAIN_FLOOR_DB: AecConstants.DEFAULT_GAIN_FLOOR_DB,
            AecParamKeys.DEREVERB_ENABLED: False,
            AecParamKeys.DEREVERB_STRENGTH: int(AecConstants.DEFAULT_DEREVERB_STRENGTH),
            AecParamKeys.ROOM_RT60_MS: AecConstants.DEFAULT_RT60_MS,
            AecParamKeys.EARLY_REFLECT_MS: AecConstants.DEFAULT_EARLY_REFLECT_MS,
            AecParamKeys.DIVERGENCE_GUARD: True,
        },
        NodeIds.ANC_INPUT: {
            "dev": IoNodeConstants.DEFAULT_INPUT_DEV,
            "trim": 0.0,
            "delayComp": 2.5,
            "phaseInvert": False,
        },
        NodeIds.ANC_FILTER: {
            "strength": 85,
            "depthDb": -18.0,
            "phaseAlign": 0.0,
            "leakProtect": 45,
            "filterBand": "full",
            "filterOrder": "128",
            "muStep": 0.015,
        },
        NodeIds.GATE: {
            GateParamKeys.THRESH: GateConstants.DEFAULT_THRESH_DB,
            GateParamKeys.CLOSE_THRESH: GateConstants.DEFAULT_CLOSE_THRESH_DB,
            GateParamKeys.ATTACK: GateConstants.DEFAULT_ATTACK_MS,
            GateParamKeys.HOLD: int(GateConstants.DEFAULT_HOLD_MS),
            GateParamKeys.RELEASE: int(GateConstants.DEFAULT_RELEASE_MS),
            GateParamKeys.FLOOR: int(GateConstants.DEFAULT_FLOOR_DB),
            GateParamKeys.DETECT_MODE: LevelDetectMode.RMS.value,
            GateParamKeys.RMS_WINDOW_MS: GateConstants.DEFAULT_RMS_WINDOW_MS,
            GateParamKeys.SIDECHAIN_ENABLED: True,
            GateParamKeys.SIDECHAIN_HPF_HZ: GateConstants.DEFAULT_SIDECHAIN_HPF_HZ,
            GateParamKeys.SIDECHAIN_LPF_HZ: GateConstants.DEFAULT_SIDECHAIN_LPF_HZ,
            GateParamKeys.AUTO_FLOOR_MARGIN: True,
            GateParamKeys.LOOKAHEAD_MS: GateConstants.CHAIN_DEFAULT_LOOKAHEAD_MS,
        },
        NodeIds.SPEECH_GATE: SettingsNodeRules.s_GetDefaults(NodeIds.SPEECH_GATE),
        NodeIds.DENOISE: SettingsNodeRules.s_GetDefaults(NodeIds.DENOISE),
        NodeIds.HPF: {
            HpfParamKeys.CUTOFF: int(HpfConstants.DEFAULT_CUTOFF_HZ),
            HpfParamKeys.SLOPE: HpfSlopeOrder.ORDER_3.value,
            HpfParamKeys.Q_FACTOR: HpfConstants.DEFAULT_Q_FACTOR,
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
            CompressorParamKeys.DETECT_MODE: LevelDetectMode.RMS.value,
            CompressorParamKeys.RMS_WINDOW_MS: CompressorConstants.DEFAULT_RMS_WINDOW_MS,
            CompressorParamKeys.SIDECHAIN_HPF_HZ: CompressorConstants.DEFAULT_SIDECHAIN_HPF_HZ,
            CompressorParamKeys.AUTO_RELEASE: CompressorConstants.DEFAULT_AUTO_RELEASE,
        },
        NodeIds.EQ: SettingsNodeRules.s_GetDefaults(NodeIds.EQ),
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
            IoNodeParamKeys.GAIN_SMOOTH_MS: IoNodeConstants.DEFAULT_SMOOTH_MS,
        },
    }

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
                NodeIdNormalizer.s_ToDomNodeId(node_id): NodePosition2D(x=place_x, y=place_y)
                for node_id, (place_x, place_y) in (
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
                saved_at_iso=UtcClock.s_NowIso(),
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
