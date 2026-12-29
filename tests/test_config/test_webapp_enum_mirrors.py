"""The webapp's node ids, config modes and live states must equal the backend's."""

import re
from pathlib import Path

from src.api.model_download_record.enums import ModelDownloadState
from src.audio.dual_track_recorder_service.enums import RecorderStatus
from src.audio.enums import (
    AudioEngineStatus,
    HostApiType,
    MonitorOutputTarget,
    OutputSinkState,
    VirtualOutputSource,
)
from src.audio.loopback_reference_service.enums import LoopbackCaptureState
from src.common.enums import RuntimeEnvironmentMode
from src.config.enums import UsageProfile
from src.config.import_report_constants.enums import ImportAction
from src.dsp_core import NodeConfigMode, NodeIds, VoiceActivityState
from src.dsp_graph.enums import AuditionMode, InputPortRole
from src.dsp_graph.pipeline_fault_summary import PipelineFaultSummary
from src.dsp_inference.enums import ModelAssetId
from src.dsp_math import LevelDetectMode
from src.dsp_nodes.aec.enums import AecDelayMode, AecOperatingState
from src.dsp_nodes.eq.eq_voice_preset.enums import VoicePitch
from src.dsp_nodes.gate.enums import GateState
from src.dsp_nodes.limiter import LimiterReactionMode
from src.dsp_nodes.speech_gate.enums import VadBackendId
from src.hardware import FigureBasis, HardwareTier, HardwareWarningId, ReportState

SOURCE = Path(__file__).resolve().parents[2] / "frontend" / "webapp" / "src"


class TestWebappEnumMirrors:
    """Static comparison of the TypeScript unions and lists with the Python definitions."""

    def test_unions_and_node_list_match_the_backend(self) -> None:
        """A node, mode, speech state or detector the page does not know fails here."""
        try:
            types = (SOURCE / "types" / "pipeline.ts").read_text(encoding="utf-8")
            node_ids = {
                value
                for name, value in vars(NodeIds).items()
                if name.isupper() and isinstance(value, str)
            }
            for name, expected in (
                ("NodeId", node_ids),
                ("ConfigMode", {mode.value for mode in NodeConfigMode}),
                ("VoiceActivityState", {state.value for state in VoiceActivityState}),
                ("VadBackendId", {backend.value for backend in VadBackendId}),
                ("GateState", {state.value for state in GateState}),
            ):
                union = re.search(rf"type {name} =([^;]+);", types)
                assert union is not None, name
                assert set(re.findall(r"'(\w+)'", union.group(1))) == expected, name

            defaults = (SOURCE / "constants" / "pipelineDefaults.ts").read_text(encoding="utf-8")
            listed = re.search(r"ALL_CANVAS_NODES[^=]*= \[(.*?)\]", defaults, re.S)
            assert listed is not None
            assert set(re.findall(r"'(\w+)'", listed.group(1))) == node_ids
        except Exception:
            raise
        finally:
            pass

    def test_hardware_unions_match_the_backend(self) -> None:
        """A tier, state, basis or warning the page does not know fails here."""
        try:
            api = (SOURCE / "types" / "hardware.ts").read_text(encoding="utf-8")
            for pattern, values in (
                (r"HARDWARE_TIERS = \[(.*?)\]", HardwareTier),
                (r"type HardwareState =([^;]+);", ReportState),
                (r"type FigureBasis =([^;]+);", FigureBasis),
                (r"type HardwareWarningId =([^;]+);", HardwareWarningId),
            ):
                listed = re.search(pattern, api)
                assert listed is not None, pattern
                expected = {entry.value for entry in values}
                assert set(re.findall(r"'(\w+)'", listed.group(1))) == expected, pattern
        except Exception:
            raise
        finally:
            pass

    def test_engine_routing_and_transfer_words_match_the_backend(self) -> None:
        """A status, target, role, import result or pitch the page does not know fails here."""
        try:
            for source, pattern, values in (
                ("types/engineStatus.ts", r"type EngineStatus =([^;]+);", AudioEngineStatus),
                ("types/outputRouting.ts", r"type VirtualSource =([^;]+);", VirtualOutputSource),
                ("types/outputRouting.ts", r"type MonitorTarget =([^;]+);", MonitorOutputTarget),
                ("types/outputRouting.ts", r"type SinkState =([^;]+);", OutputSinkState),
                ("types/pipeline.ts", r"AUDITION_MODES = \[(.*?)\]", AuditionMode),
                ("types/pipeline.ts", r"type InputPortRole =([^;]+);", InputPortRole),
                (
                    "workstation/modelsApi.ts",
                    r"DOWNLOAD_STATES = \[(.*?)\]",
                    ModelDownloadState,
                ),
                ("constants/settingsTransfer.ts", r"IMPORT_ACTIONS = \[(.*?)\]", ImportAction),
                ("constants/eqPresetConstants.ts", r"type VoicePitch =([^;]+);", VoicePitch),
                ("types/nodeChoices.ts", r"type EchoDelayMode =([^;]+);", AecDelayMode),
                ("types/nodeChoices.ts", r"type DetectMode =([^;]+);", LevelDetectMode),
                (
                    "types/nodeChoices.ts",
                    r"type LimiterReactionMode =([^;]+);",
                    LimiterReactionMode,
                ),
            ):
                text = (SOURCE / source).read_text(encoding="utf-8")
                listed = re.search(pattern, text, re.S)
                assert listed is not None, pattern
                expected = {entry.value for entry in values}
                assert set(re.findall(r"'(\w+)'", listed.group(1))) == expected, pattern
        except Exception:
            raise
        finally:
            pass

    def test_single_words_match_the_backend(self) -> None:
        """A saved answer, state or mode that the page compares with is the word of the app."""
        try:
            for source, words in (
                (
                    "workstation/profileList.ts",
                    f"PROFILE_SKIPPED = '{UsageProfile.SKIPPED.value}';",
                ),
                (
                    "workstation/serverState.ts",
                    f"data.recorder_status === '{RecorderStatus.FINALIZING.value}'",
                ),
                (
                    "constants/aecUiConstants.ts",
                    f"STATE_IDLE = '{AecOperatingState.IDLE_NO_REF.value}';",
                ),
                (
                    "review/reviewFormat.ts",
                    f"take.environment_mode === '{RuntimeEnvironmentMode.IMPLEMENTED_ONLY.value}'",
                ),
                (
                    "workstation/speakerCapture.ts",
                    f"CAPTURE_OPENING = '{LoopbackCaptureState.OPENING.value}';",
                ),
                (
                    "workstation/speakerCapture.ts",
                    f"CAPTURE_LOST = '{LoopbackCaptureState.LOST.value}';",
                ),
                (
                    "constants/dspHealthUiConstants.ts",
                    f"MONITOR_COPY_MARK = '{PipelineFaultSummary.AUDITION_ID_SUFFIX}';",
                ),
                (
                    "constants/micConstants.ts",
                    f"UNKNOWN_MIC_SYSTEM = '{HostApiType.OTHER.value}';",
                ),
                (
                    "workstation/speechGateModelStore.ts",
                    f"SILERO_MODEL_ID = '{ModelAssetId.SILERO.value}';",
                ),
            ):
                assert words in (SOURCE / source).read_text(encoding="utf-8"), words
        except Exception:
            raise
        finally:
            pass

    def test_default_sound_system_matches_the_backend(self) -> None:
        """The sound system of a fresh microphone choice is the app's name of WASAPI."""
        try:
            text = (SOURCE / "constants" / "micConstants.ts").read_text(encoding="utf-8")
            assert f"DEFAULT_MIC_SYSTEM = '{HostApiType.WASAPI.value}';" in text
        except Exception:
            raise
        finally:
            pass
