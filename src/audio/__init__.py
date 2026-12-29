"""Audio I/O capture, SPSC ring buffer, WASAPI loopback, device discovery, and A/B recorder."""

from src.audio.audio_device_info import AudioDeviceInfo
from src.audio.audio_engine_config import AudioEngineConfig
from src.audio.audio_engine_constants import AudioEngineConstants
from src.audio.audio_engine_json_keys import AudioEngineJsonKeys
from src.audio.audio_engine_service import AudioEngineService
from src.audio.audio_package_info import AudioPackageInfo
from src.audio.browser_audio_stream_service import BrowserAudioStreamService
from src.audio.browser_stream_constants import BrowserStreamConstants
from src.audio.command_executor_constants import CommandExecutorConstants
from src.audio.device_constants import DeviceConstants
from src.audio.device_discovery_service import DeviceDiscoveryService
from src.audio.device_json_keys import DeviceJsonKeys
from src.audio.drift_corrected_output_feed import DriftCorrectedOutputFeed
from src.audio.dsp_error_tracker import DspErrorTracker
from src.audio.dsp_worker_thread import DspWorkerThread
from src.audio.dual_track_recorder_service import DualTrackRecorderService
from src.audio.dual_track_recorder_service.enums import RecorderStatus
from src.audio.engine_block_processor import EngineBlockProcessor
from src.audio.engine_config_change import EngineConfigChange
from src.audio.engine_config_change.enums import ReconfigureOutcome
from src.audio.enums import (
    AudioDeviceDirection,
    AudioEngineStatus,
    BufferSizePreset,
    HostApiType,
    LoopbackReadState,
    MonitorOutputTarget,
    OutputSinkState,
    TrackKind,
    VirtualOutputSource,
)
from src.audio.float32_wav_file_writer import Float32WavFileWriter
from src.audio.hardware_output_bus import HardwareOutputBus
from src.audio.hardware_output_stream_service import HardwareOutputStreamService
from src.audio.i_audio_backend_provider import IAudioBackendProvider
from src.audio.i_audio_stream_factory import IAudioStreamFactory
from src.audio.i_loopback_stream import ILoopbackStream
from src.audio.i_loopback_stream_factory import ILoopbackStreamFactory
from src.audio.i_managed_audio_stream import IManagedAudioStream
from src.audio.i_monitor_block_sink import IMonitorBlockSink
from src.audio.i_node_command_executor import INodeCommandExecutor
from src.audio.i_output_block_sink import IOutputBlockSink
from src.audio.i_reference_block_source import IReferenceBlockSource
from src.audio.i_take_block_sink import ITakeBlockSink
from src.audio.input_reconnect_constants import InputReconnectConstants
from src.audio.input_reconnect_pass import InputReconnectPass
from src.audio.interrupted_take_restorer import InterruptedTakeRestorer
from src.audio.loopback_capture_link import LoopbackCaptureLink
from src.audio.loopback_client_handles import LoopbackClientHandles
from src.audio.loopback_clock_synchronizer import LoopbackClockSynchronizer
from src.audio.loopback_device_info import LoopbackDeviceInfo
from src.audio.loopback_diagnostics import LoopbackDiagnostics
from src.audio.loopback_json_keys import LoopbackJsonKeys
from src.audio.loopback_packet import LoopbackPacket
from src.audio.loopback_reference_service import LoopbackReferenceService
from src.audio.loopback_reference_service.enums import LoopbackCaptureState
from src.audio.loopback_sync_constants import LoopbackSyncConstants
from src.audio.loopback_target import LoopbackTarget
from src.audio.loopback_target_controller import LoopbackTargetController
from src.audio.loopback_target_resolver import LoopbackTargetResolver
from src.audio.master_output_constants import MasterOutputConstants
from src.audio.microphone_link import MicrophoneLink
from src.audio.output_cut_fader import OutputCutFader
from src.audio.output_sink_json_keys import OutputSinkJsonKeys
from src.audio.output_sink_status import OutputSinkStatus
from src.audio.packet_timing_snapshot import PacketTimingSnapshot
from src.audio.pending_command import PendingCommand
from src.audio.port_audio_library import PortAudioLibrary
from src.audio.reconnect_constants import ReconnectConstants
from src.audio.reconnect_supervisor import ReconnectSupervisor
from src.audio.recorder_constants import RecorderConstants
from src.audio.recording_library import RecordingLibrary
from src.audio.recording_manifest import RecordingManifest
from src.audio.recording_manifest_keys import RecordingManifestKeys
from src.audio.running_take import RunningTake
from src.audio.sound_device_backend_provider import SoundDeviceBackendProvider
from src.audio.sound_device_managed_stream import SoundDeviceManagedStream
from src.audio.sound_device_stream_factory import SoundDeviceStreamFactory
from src.audio.take_finisher import TakeFinisher
from src.audio.track_level_accumulator import TrackLevelAccumulator
from src.audio.track_levels import TrackLevels
from src.audio.virtual_cable_constants import VirtualCableConstants
from src.audio.virtual_cable_detector import VirtualCableDetector
from src.audio.wasapi_audio_client import WasapiAudioClient
from src.audio.wasapi_com_vtable_caller import WasapiComVtableCaller
from src.audio.wasapi_loopback_constants import WasapiLoopbackConstants
from src.audio.wasapi_loopback_enumerator import WasapiLoopbackEnumerator
from src.audio.wasapi_loopback_stream import WasapiLoopbackStream
from src.audio.wasapi_loopback_stream_factory import WasapiLoopbackStreamFactory
from src.audio.wasapi_mix_format import WasapiMixFormat
from src.audio.wasapi_prop_variant_struct import WasapiPropVariantStruct
from src.audio.wasapi_property_key_struct import WasapiPropertyKeyStruct
from src.audio.wasapi_render_endpoint import WasapiRenderEndpoint
from src.audio.wasapi_silent_render_keeper import WasapiSilentRenderKeeper
from src.audio.wav_track_writer import WavTrackWriter
from src.audio.wave_format_ex_struct import WaveFormatExStruct
from src.audio.wave_format_extensible_struct import WaveFormatExtensibleStruct
from src.audio.worker_command_executor import WorkerCommandExecutor

# SPSC ring classes live in src.dsp_math; this package keeps their one re-export (plan M13, Q1).
from src.dsp_math import (
    RingBufferConstants,
    RingBufferKeys,
    RingBufferMetrics,
    SpscRingBuffer,
)

__all__ = [
    "LoopbackClientHandles",
    "OutputSinkState",
    "OutputSinkStatus",
    "TakeFinisher",
    "TrackLevelAccumulator",
    "TrackLevels",
    "AudioEngineJsonKeys",
    "LoopbackSyncConstants",
    "OutputCutFader",
    "OutputSinkJsonKeys",
    "LoopbackJsonKeys",
    "Float32WavFileWriter",
    "AudioDeviceDirection",
    "AudioDeviceInfo",
    "AudioEngineConfig",
    "AudioEngineConstants",
    "AudioEngineService",
    "AudioEngineStatus",
    "AudioPackageInfo",
    "BrowserAudioStreamService",
    "BrowserStreamConstants",
    "BufferSizePreset",
    "CommandExecutorConstants",
    "DeviceConstants",
    "DeviceDiscoveryService",
    "DeviceJsonKeys",
    "DriftCorrectedOutputFeed",
    "DspErrorTracker",
    "DspWorkerThread",
    "DualTrackRecorderService",
    "EngineBlockProcessor",
    "EngineConfigChange",
    "HardwareOutputBus",
    "HardwareOutputStreamService",
    "HostApiType",
    "IAudioBackendProvider",
    "IAudioStreamFactory",
    "ILoopbackStream",
    "ILoopbackStreamFactory",
    "IManagedAudioStream",
    "IMonitorBlockSink",
    "INodeCommandExecutor",
    "IOutputBlockSink",
    "IReferenceBlockSource",
    "ITakeBlockSink",
    "InputReconnectConstants",
    "InputReconnectPass",
    "LoopbackCaptureLink",
    "LoopbackCaptureState",
    "LoopbackClockSynchronizer",
    "LoopbackDeviceInfo",
    "LoopbackDiagnostics",
    "LoopbackPacket",
    "LoopbackReadState",
    "PacketTimingSnapshot",
    "LoopbackReferenceService",
    "LoopbackTarget",
    "LoopbackTargetController",
    "LoopbackTargetResolver",
    "MasterOutputConstants",
    "MicrophoneLink",
    "MonitorOutputTarget",
    "PendingCommand",
    "PortAudioLibrary",
    "ReconnectConstants",
    "ReconnectSupervisor",
    "RecorderConstants",
    "ReconfigureOutcome",
    "RecorderStatus",
    "InterruptedTakeRestorer",
    "RecordingLibrary",
    "RecordingManifest",
    "RecordingManifestKeys",
    "RunningTake",
    "RingBufferConstants",
    "RingBufferKeys",
    "RingBufferMetrics",
    "SoundDeviceBackendProvider",
    "SoundDeviceManagedStream",
    "SoundDeviceStreamFactory",
    "SpscRingBuffer",
    "TrackKind",
    "VirtualCableConstants",
    "VirtualCableDetector",
    "VirtualOutputSource",
    "WasapiAudioClient",
    "WasapiComVtableCaller",
    "WasapiLoopbackConstants",
    "WasapiLoopbackEnumerator",
    "WasapiLoopbackStream",
    "WasapiLoopbackStreamFactory",
    "WasapiMixFormat",
    "WasapiPropVariantStruct",
    "WasapiPropertyKeyStruct",
    "WasapiRenderEndpoint",
    "WasapiSilentRenderKeeper",
    "WavTrackWriter",
    "WaveFormatExStruct",
    "WaveFormatExtensibleStruct",
    "WorkerCommandExecutor",
]
