"""Shared model inference: ONNX sessions, pinned model files and GPU adapter detection.

Importing this package loads no inference runtime; onnxruntime is imported only when a session
is created.
"""

from src.dsp_inference.enums import GpuVendor, InferenceDevice
from src.dsp_inference.gpu_adapter_info import GpuAdapterInfo
from src.dsp_inference.gpu_adapter_probe import GpuAdapterProbe
from src.dsp_inference.gpu_scheduling_priority import GpuSchedulingPriority
from src.dsp_inference.i_hop_handler import IHopHandler
from src.dsp_inference.inference_constants import InferenceConstants
from src.dsp_inference.inworld_hop_handler import InworldHopHandler
from src.dsp_inference.inworld_runtime_locator import InworldRuntimeLocator
from src.dsp_inference.model_asset_catalog import ModelAssetCatalog
from src.dsp_inference.model_asset_locator import ModelAssetLocator
from src.dsp_inference.model_asset_spec import ModelAssetSpec
from src.dsp_inference.onnx_session_host import OnnxSessionHost
from src.dsp_inference.shared_hop_channel import SharedHopChannel

__all__ = [
    "GpuAdapterInfo",
    "GpuAdapterProbe",
    "GpuSchedulingPriority",
    "GpuVendor",
    "IHopHandler",
    "InferenceConstants",
    "InferenceDevice",
    "InworldHopHandler",
    "InworldRuntimeLocator",
    "ModelAssetCatalog",
    "ModelAssetLocator",
    "ModelAssetSpec",
    "OnnxSessionHost",
    "SharedHopChannel",
]
