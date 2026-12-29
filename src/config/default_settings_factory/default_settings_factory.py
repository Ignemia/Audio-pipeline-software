"""Single source of truth for factory-default node params, positions, and topology."""

from copy import deepcopy
from datetime import datetime, timezone
from typing import TYPE_CHECKING, ClassVar

from src import AppMetadata
from src.common import NodeIdNormalizer
from src.config.canvas_layout_constants import CanvasLayoutConstants
from src.config.global_settings_model import GlobalSettingsModel
from src.config.node_position2_d import NodePosition2D
from src.config.node_settings_model import NodeSettingsModel
from src.config.settings_schema_constants import SettingsSchemaConstants
from src.config.ui_window_settings import UiWindowSettings
from src.dsp_core import DspBaseConstants, NodeConfigMode
from src.dsp_graph import AuditionSelection, GraphConstants, GraphEdge
from src.dsp_math import CurveType
from src.dsp_nodes.compressor import CompressorConstants
from src.dsp_nodes.denoise import DenoiseParameterConfig
from src.dsp_nodes.eq import EqConstants
from src.dsp_nodes.io_common import IoNodeConstants
from src.dsp_nodes.limiter import LimiterConstants

if TYPE_CHECKING:
    from src.config.user_settings_document import UserSettingsDocument


class DefaultSettingsFactory:
    """Single source of truth for factory-default node params, positions, and topology."""

    DEFAULT_ACTIVE_NODE_IDS: ClassVar[tuple[str, ...]] = (
        "input",
        "gate",
        "aec",
        "hpf",
        "speech_gate",
        "denoise",
        "eq",
        "limiter",
        "comp",
        "output",
    )

    DEFAULT_EDGE_CHAIN: ClassVar[tuple[tuple[str, str], ...]] = (
        ("input", "gate"),
        ("gate", "aec"),
        ("aec", "hpf"),
        ("hpf", "speech_gate"),
        ("speech_gate", "denoise"),
        ("denoise", "eq"),
        ("eq", "limiter"),
        ("limiter", "comp"),
        ("comp", "output"),
    )

    DEFAULT_NODE_PARAMS: ClassVar[dict[str, dict[str, object]]] = {
        "input": {
            "dev": "",
            "trim": 0.0,
            "dcBlock": True,
            "phaseInvert": False,
            "gainSmoothMs": 5.0,
        },
        "aec": {
            "cancelSpeakerLoop": True,
            "refDevice": DspBaseConstants.DEFAULT_SPEAKER_ID,
            "aecStrength": 75,
            "tailMs": 128.0,
            "delayMode": "auto",
            "manualDelayMs": 0.0,
            "stepSize": 0.45,
            "dtdSensitivity": 0.55,
            "resDepthDb": 18.0,
            "gainFloorDb": -24.0,
            "dereverbEnabled": False,
            "dereverbStrength": 45,
            "roomRt60Ms": 450.0,
            "earlyReflectMs": 32.0,
            "divergenceGuard": True,
        },
        "anc_input": {
            "dev": "Realtek Audio (Rear Ambient Mic)",
            "trim": 0.0,
            "delayComp": 2.5,
            "phaseInvert": False,
        },
        "anc_filter": {
            "strength": 85,
            "depthDb": -18.0,
            "phaseAlign": 0.0,
            "leakProtect": 45,
            "filterBand": "Full Band (40 Hz - 8 kHz)",
            "filterOrder": "128 Taps (NLMS)",
            "muStep": 0.015,
        },
        "gate": {
            "thresh": -48.0,
            "closeThresh": -54.0,
            "attack": 2.0,
            "hold": 150,
            "release": 200,
            "floor": -40,
            "detectMode": "RMS",
            "rmsWindowMs": 15.0,
            "sidechainEnabled": True,
            "sidechainHpfHz": 250.0,
            "sidechainLpfHz": 4500.0,
            "autoFloorMargin": True,
            "lookaheadMs": 20.0,
        },
        "speech_gate": {
            "preset": "conversation",
            "sensitivity": 50.0,
            "gateMode": "gate",
            "failPolicy": "fail_open",
            "backend": "silero_onnx",
            "onThresh": 0.50,
            "offThresh": 0.35,
            "onsetMs": 40.0,
            "hangoverMs": 300.0,
            "minHoldMs": 150.0,
            "singingOpensGate": False,
            "pttReleaseAlign": True,
            "lookaheadMs": 120,
            "attackMs": 5.0,
            "releaseMs": 40.0,
            "smoothMs": 20.0,
            "floorDb": -120.0,
            "minLevelDb": -50.0,
            "modelPath": "",
        },
        "denoise": DenoiseParameterConfig().m_get_defaults(),
        "hpf": {
            "cutoff": 85,
            "slope": "18 dB/oct",
            "qFactor": 0.707,
        },
        "comp": {
            "thresh": CompressorConstants.DEFAULT_THRESH_DB,
            "ratio": CompressorConstants.DEFAULT_RATIO,
            "knee": CompressorConstants.DEFAULT_KNEE_DB,
            "attack": CompressorConstants.DEFAULT_ATTACK_MS,
            "release": CompressorConstants.DEFAULT_RELEASE_MS,
            "lookahead": CompressorConstants.DEFAULT_LOOKAHEAD_MS,
            "makeup": CompressorConstants.DEFAULT_MAKEUP_DB,
            "whisperBoost": CompressorConstants.DEFAULT_WHISPER_BOOST_DB,
            "yellTame": CompressorConstants.DEFAULT_YELL_TAME_PCT,
            "targetVol": CompressorConstants.DEFAULT_TARGET_VOL_DB,
            "detectMode": "RMS",
            "rmsWindowMs": CompressorConstants.DEFAULT_RMS_WINDOW_MS,
            "sidechainHpfHz": CompressorConstants.DEFAULT_SIDECHAIN_HPF_HZ,
            "autoRelease": CompressorConstants.DEFAULT_AUTO_RELEASE,
        },
        "eq": {
            "bandCount": EqConstants.DEFAULT_BANDS,
            "frequencies": list(EqConstants.DEFAULT_FREQUENCIES),
            "gains": [0.0] * EqConstants.DEFAULT_BANDS,
            "curveType": CurveType.PCHIP.value,
            "slopes": [0.0] * EqConstants.DEFAULT_BANDS,
            "slopeManual": [0] * EqConstants.DEFAULT_BANDS,
            "lockHorizontal": True,
            "lockVertical": False,
            "outGain": 0.0,
        },
        "limiter": {
            "ceiling": LimiterConstants.DEFAULT_CEILING_DB,
            "release": LimiterConstants.DEFAULT_RELEASE_MS,
            "lookahead": LimiterConstants.DEFAULT_LOOKAHEAD_MS,
            "holdMs": LimiterConstants.DEFAULT_HOLD_MS,
            "reactionMode": "fast",
            "truePeak": LimiterConstants.DEFAULT_TRUE_PEAK,
            "autoRelease": LimiterConstants.DEFAULT_AUTO_RELEASE,
        },
        "output": {
            "dest": IoNodeConstants.DEFAULT_OUTPUT_DEST,
            "gain": 0.0,
            "outputCap": 0.0,
            "gainSmoothMs": 5.0,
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
    def s_CreateDefaultDocument() -> "UserSettingsDocument":
        """Build complete factory-default UserSettingsDocument."""
        try:
            from src.config.user_settings_document import UserSettingsDocument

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
