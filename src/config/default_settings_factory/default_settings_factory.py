"""Single source of truth for factory-default node params, positions, and topology."""

from copy import deepcopy
from datetime import datetime, timezone
from typing import TYPE_CHECKING, ClassVar

from src import AppMetadata
from src.config.global_settings_model import GlobalSettingsModel
from src.config.node_position2_d import NodePosition2D
from src.config.node_settings_model import NodeSettingsModel
from src.config.settings_schema_constants import SettingsSchemaConstants
from src.config.ui_window_settings import UiWindowSettings
from src.dsp_core import NodeConfigMode
from src.dsp_graph import AuditionSelection, GraphConstants, GraphEdge

if TYPE_CHECKING:
    from src.config.user_settings_document import UserSettingsDocument


class DefaultSettingsFactory:
    """Single source of truth for factory-default node params, positions, and topology."""

    DEFAULT_ACTIVE_NODE_IDS: ClassVar[tuple[str, ...]] = (
        "input",
        "gate",
        "aec",
        "denoise",
        "hpf",
        "speech_gate",
        "eq",
        "limiter",
        "comp",
        "output",
    )

    DEFAULT_EDGE_CHAIN: ClassVar[tuple[tuple[str, str], ...]] = (
        ("input", "gate"),
        ("gate", "aec"),
        ("aec", "denoise"),
        ("denoise", "hpf"),
        ("hpf", "speech_gate"),
        ("speech_gate", "eq"),
        ("eq", "limiter"),
        ("limiter", "comp"),
        ("comp", "output"),
    )

    DEFAULT_NODE_POSITIONS: ClassVar[dict[str, tuple[float, float]]] = {
        "node-input": (40.0, 70.0),
        "node-gate": (300.0, 70.0),
        "node-aec": (520.0, 70.0),
        "node-hpf": (745.0, 70.0),
        "node-speech-gate": (975.0, 70.0),
        "node-limiter": (895.0, 235.0),
        "node-comp": (655.0, 235.0),
        "node-output": (400.0, 235.0),
        "node-anc-input": (40.0, 390.0),
        "node-anc-filter": (260.0, 390.0),
        "node-denoise": (480.0, 390.0),
        "node-eq": (700.0, 390.0),
    }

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
            "refDevice": "default",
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
        "formant_vad": {
            "preset": "conversation",
            "sensitivity": 50.0,
            "gateMode": "gate",
            "failPolicy": "fail_open",
            "onThresh": 0.50,
            "offThresh": 0.35,
            "onsetMs": 40.0,
            "hangoverMs": 300.0,
            "minHoldMs": 150.0,
            "pttReleaseAlign": True,
            "lookaheadMs": 120,
            "attackMs": 5.0,
            "releaseMs": 40.0,
            "smoothMs": 20.0,
            "floorDb": -120.0,
            "minLevelDb": -50.0,
        },
        "denoise": {
            "model": "RNNoise",
            "limit": 28,
            "quality": "float32",
            "hopSize": "10 ms (480 spl)",
            "sampleLength": "5 seconds",
            "vadThresh": 0.50,
        },
        "hpf": {
            "cutoff": 85,
            "slope": "18 dB/oct",
            "qFactor": 0.707,
        },
        "comp": {
            "thresh": -20.0,
            "ratio": 3.5,
            "knee": 6.0,
            "attack": 12.0,
            "release": 100.0,
            "lookahead": 0.0,
            "makeup": 2.5,
            "whisperBoost": 4.5,
            "yellTame": 45.0,
            "targetVol": 0.0,
            "detectMode": "RMS",
            "rmsWindowMs": 10.0,
            "sidechainHpfHz": 100.0,
            "autoRelease": True,
        },
        "eq": {
            "bandCount": 10,
            "frequencies": [31, 63, 125, 250, 500, 1000, 2000, 4000, 8000, 16000],
            "gains": [-14.0, -8.0, -5.0, -6.0, -2.0, 1.0, 4.0, 6.0, 2.5, 0.0],
            "curveType": "bezier",
            "lockHorizontal": True,
            "lockVertical": False,
            "outGain": 0.0,
        },
        "limiter": {
            "ceiling": -1.0,
            "release": 35.0,
            "lookahead": 1.5,
            "holdMs": 0.5,
            "reactionMode": "fast",
            "truePeak": True,
            "autoRelease": True,
        },
        "output": {
            "dest": "VB-Cable In",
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
            from src.api import NodeIdNormalizer

            norm = NodeIdNormalizer.s_Normalize(raw_id)
            hyphenated = norm.replace(
                SettingsSchemaConstants.ANCHOR_UNDERSCORE,
                SettingsSchemaConstants.ANCHOR_HYPHEN,
            )
            return f"{SettingsSchemaConstants.DOM_PREFIX}{hyphenated}"
        except Exception:
            return f"{SettingsSchemaConstants.DOM_PREFIX}{raw_id}"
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
        except Exception:
            return {}
        finally:
            pass

    @staticmethod
    def s_CreateDefaultActiveNodes() -> list[str]:
        """Return default active canvas node IDs."""
        try:
            return list(DefaultSettingsFactory.DEFAULT_ACTIVE_NODE_IDS)
        except Exception:
            return []
        finally:
            pass

    @staticmethod
    def s_CreateDefaultEdges() -> list[GraphEdge]:
        """Return default linear GraphEdge objects."""
        try:
            return [
                GraphEdge(src, dst) for src, dst in DefaultSettingsFactory.DEFAULT_EDGE_CHAIN
            ]
        except Exception:
            return []
        finally:
            pass

    @staticmethod
    def s_CreateDefaultPositions() -> dict[str, NodePosition2D]:
        """Return default 2D canvas positions for all nodes."""
        try:
            return {
                dom_id: NodePosition2D(x=coords[0], y=coords[1])
                for dom_id, coords in DefaultSettingsFactory.DEFAULT_NODE_POSITIONS.items()
            }
        except Exception:
            return {}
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
