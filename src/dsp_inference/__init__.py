"""Shared model inference: ONNX sessions, pinned model files and GPU adapter detection.

Importing this package loads no inference runtime; onnxruntime is imported only when a session
is created.
"""

from src.dsp_inference.delayed_hop_handler import DelayedHopHandler
from src.dsp_inference.enums import (
    GpuVendor,
    HopChannelStatus,
    HopChannelWord,
    InferenceDevice,
    InferenceDeviceKey,
    ModelAssetId,
)
from src.dsp_inference.gpu_adapter_info import GpuAdapterInfo
from src.dsp_inference.gpu_adapter_probe import GpuAdapterProbe
from src.dsp_inference.gpu_bus_locator import GpuBusLocator
from src.dsp_inference.gpu_scheduling_priority import GpuSchedulingPriority
from src.dsp_inference.gpu_scheduling_priority.enums import GpuSchedulingLevel
from src.dsp_inference.hop_channel_child import HopChannelChild
from src.dsp_inference.hop_channel_parent import HopChannelParent
from src.dsp_inference.i_hop_handler import IHopHandler
from src.dsp_inference.i_inworld_runtime_locator import IInworldRuntimeLocator
from src.dsp_inference.inference_constants import InferenceConstants
from src.dsp_inference.inference_device_catalog import InferenceDeviceCatalog
from src.dsp_inference.inference_device_info import InferenceDeviceInfo
from src.dsp_inference.inworld_child_process import InworldChildProcess
from src.dsp_inference.inworld_hop_handler import InworldHopHandler
from src.dsp_inference.inworld_runtime_locator import InworldRuntimeLocator
from src.dsp_inference.inworld_runtime_probe import InworldRuntimeProbe
from src.dsp_inference.inworld_runtime_state import InworldRuntimeState
from src.dsp_inference.mlx_hop_handler import MlxHopHandler
from src.dsp_inference.mlx_runtime_locator import MlxRuntimeLocator
from src.dsp_inference.model_asset_catalog import ModelAssetCatalog
from src.dsp_inference.model_asset_locator import ModelAssetLocator
from src.dsp_inference.model_asset_spec import ModelAssetSpec
from src.dsp_inference.npu_probe import NpuProbe
from src.dsp_inference.onnx_session_host import OnnxSessionHost
from src.dsp_inference.pinned_model_fetcher import PinnedModelFetcher
from src.dsp_inference.windows_ml_catalog import WindowsMlCatalog

__all__ = [
    "DelayedHopHandler",
    "GpuAdapterInfo",
    "GpuAdapterProbe",
    "GpuBusLocator",
    "GpuSchedulingLevel",
    "GpuSchedulingPriority",
    "GpuVendor",
    "HopChannelChild",
    "HopChannelParent",
    "HopChannelStatus",
    "HopChannelWord",
    "IHopHandler",
    "IInworldRuntimeLocator",
    "InferenceConstants",
    "InferenceDevice",
    "InferenceDeviceCatalog",
    "InferenceDeviceInfo",
    "InferenceDeviceKey",
    "InworldChildProcess",
    "InworldHopHandler",
    "InworldRuntimeLocator",
    "InworldRuntimeProbe",
    "InworldRuntimeState",
    "MlxHopHandler",
    "MlxRuntimeLocator",
    "ModelAssetId",
    "ModelAssetCatalog",
    "ModelAssetLocator",
    "ModelAssetSpec",
    "NpuProbe",
    "OnnxSessionHost",
    "PinnedModelFetcher",
    "WindowsMlCatalog",
]
