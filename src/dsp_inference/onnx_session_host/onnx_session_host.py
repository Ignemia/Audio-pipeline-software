"""Lazy onnxruntime session wrapper: CI and the core run without it."""

import importlib
import importlib.util
from collections.abc import Callable
from pathlib import Path
from typing import Any

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_inference.enums import InferenceDevice
from src.dsp_inference.inference_constants import InferenceConstants
from src.dsp_inference.inference_device_info import InferenceDeviceInfo
from src.dsp_inference.windows_ml_catalog import WindowsMlCatalog


class OnnxSessionHost:
    """Single-threaded inference session on the processor, one graphics card or the NPU."""

    def __init__(self, winml: WindowsMlCatalog | None = None) -> None:
        """Start without a session; winml replaces Windows ML, which the NPU needs, in tests."""
        try:
            self.__m_winml: WindowsMlCatalog = winml or WindowsMlCatalog()
            self.__m_session: Any = None
            self.__m_input_names: tuple[str, ...] = ()
            self.__m_input_shapes: dict[str, tuple[int, ...]] = {}
            self.__m_output_names: tuple[str, ...] = ()
        except Exception as exc:
            raise RuntimeError("Failed to initialize OnnxSessionHost") from exc
        finally:
            pass

    @staticmethod
    def s_IsRuntimeAvailable() -> bool:
        """Return True when onnxruntime can be imported."""
        try:
            return importlib.util.find_spec(InferenceConstants.ONNX_MODULE) is not None
        except Exception:
            return False
        finally:
            pass

    def m_load(
        self,
        model_path: str,
        device: InferenceDeviceInfo | None = None,
    ) -> ServiceResult[bool]:
        """Create a session on the device (default: processor); errors are returned."""
        try:
            if not OnnxSessionHost.s_IsRuntimeAvailable():
                return ServiceResult.s_Err(
                    InferenceConstants.MSG_ONNX_MISSING, StatusCode.ERROR, False
                )
            ort = importlib.import_module(InferenceConstants.ONNX_MODULE)
            options = ort.SessionOptions()
            options.intra_op_num_threads = 1
            options.inter_op_num_threads = 1
            options.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
            options.enable_cpu_mem_arena = False
            kind = device.m_kind if device is not None else InferenceDevice.CPU
            if kind == InferenceDevice.NPU:
                return self.__m_load_npu(ort, model_path, options)
            providers: list[Any] = [InferenceConstants.CPU_PROVIDER]
            if device is not None and kind == InferenceDevice.DIRECTML:
                if InferenceConstants.DML_PROVIDER not in ort.get_available_providers():
                    return ServiceResult.s_Err(
                        InferenceConstants.MSG_DML_MISSING, StatusCode.ERROR, False
                    )
                options.enable_mem_pattern = False
                providers = [
                    (InferenceConstants.DML_PROVIDER, {"device_id": device.m_index}),
                    InferenceConstants.CPU_PROVIDER,
                ]
            session = ort.InferenceSession(model_path, sess_options=options, providers=providers)
            if (
                kind == InferenceDevice.DIRECTML
                and session.get_providers()[0] != InferenceConstants.DML_PROVIDER
            ):
                return ServiceResult.s_Err(
                    InferenceConstants.MSG_DML_INACTIVE, StatusCode.ERROR, False
                )
            return self.__m_adopt(session)
        except Exception as exc:
            self.m_unload()
            return ServiceResult.s_Err(
                f"{InferenceConstants.MSG_ONNX_LOAD_FAILED}: {exc}", StatusCode.ERROR, False
            )
        finally:
            pass

    def m_load_checked(
        self,
        model_path: str,
        is_expected: Callable[[], bool],
        wrong_model: str,
        device: InferenceDeviceInfo | None = None,
    ) -> ServiceResult[bool]:
        """Load a model and keep it only when is_expected() finds the tensors it needs."""
        try:
            loaded = self.m_load(model_path, device)
            if loaded.m_is_err() or is_expected():
                return loaded
            self.m_unload()
            return ServiceResult.s_Err(wrong_model, StatusCode.ERROR, False)
        except Exception as exc:
            self.m_unload()
            return ServiceResult.s_Err(
                f"{InferenceConstants.MSG_ONNX_LOAD_FAILED}: {exc}", StatusCode.ERROR, False
            )
        finally:
            pass

    def __m_load_npu(self, ort: Any, model_path: str, options: Any) -> ServiceResult[bool]:
        """Create a session that runs entirely on the Intel NPU, or fail.

        The first start compiles the model, which can take a minute; the result is kept on disk.
        """
        try:
            name = InferenceConstants.OPENVINO_PROVIDER
            registered = self.__m_winml.m_register(name, ort)
            if registered.m_is_err():
                return registered
            npu = ort.OrtHardwareDeviceType.NPU
            devices = [
                item
                for item in ort.get_ep_devices()
                if item.ep_name == name and item.device.type == npu
            ]
            if not devices:
                return ServiceResult.s_Err(
                    InferenceConstants.MSG_NPU_MISSING, StatusCode.ERROR, False
                )
            cache = Path(model_path).parent / InferenceConstants.NPU_CACHE_DIR
            cache.mkdir(exist_ok=True)
            options.add_session_config_entry(InferenceConstants.NO_CPU_FALLBACK_KEY, "1")
            options.add_provider_for_devices([devices[0]], {"cache_dir": str(cache)})
            return self.__m_adopt(ort.InferenceSession(model_path, sess_options=options))
        except Exception as exc:
            self.m_unload()
            return ServiceResult.s_Err(
                f"{InferenceConstants.MSG_NPU_LOAD_FAILED}: {exc}", StatusCode.ERROR, False
            )
        finally:
            pass

    def __m_adopt(self, session: Any) -> ServiceResult[bool]:
        """Keep a working session and what its tensors are called."""
        try:
            self.__m_session = session
            self.__m_input_names = tuple(node.name for node in session.get_inputs())
            self.__m_input_shapes = {
                node.name: tuple(dim if isinstance(dim, int) else 1 for dim in node.shape)
                for node in session.get_inputs()
            }
            self.__m_output_names = tuple(node.name for node in session.get_outputs())
            return ServiceResult.s_Ok(True, InferenceConstants.MSG_ONNX_LOADED)
        except Exception as exc:
            self.m_unload()
            return ServiceResult.s_Err(
                f"{InferenceConstants.MSG_ONNX_LOAD_FAILED}: {exc}", StatusCode.ERROR, False
            )
        finally:
            pass

    def m_is_loaded(self) -> bool:
        """Return True when a session exists."""
        try:
            return self.__m_session is not None
        except Exception:
            return False
        finally:
            pass

    def m_get_input_names(self) -> tuple[str, ...]:
        """Return the model input names (empty when not loaded)."""
        try:
            return self.__m_input_names
        except Exception:
            return ()
        finally:
            pass

    def m_get_input_shape(self, name: str) -> tuple[int, ...]:
        """Return the static input shape (symbolic dims become 1); empty when unknown."""
        try:
            return self.__m_input_shapes.get(name, ())
        except Exception:
            return ()
        finally:
            pass

    def m_get_output_names(self) -> tuple[str, ...]:
        """Return the model output names (empty when not loaded)."""
        try:
            return self.__m_output_names
        except Exception:
            return ()
        finally:
            pass

    def m_get_metadata(self) -> dict[str, str]:
        """Return the model's custom metadata (empty when not loaded)."""
        try:
            if self.__m_session is None:
                return {}
            return dict(self.__m_session.get_modelmeta().custom_metadata_map)
        except Exception:
            return {}
        finally:
            pass

    def m_run(self, feeds: dict[str, Any]) -> list[Any]:
        """Run the session; raises when not loaded (callers convert to a fault)."""
        try:
            if self.__m_session is None:
                raise RuntimeError(InferenceConstants.MSG_ONNX_NOT_LOADED)
            return list(self.__m_session.run(None, feeds))
        except Exception as exc:
            raise RuntimeError(f"{InferenceConstants.MSG_ONNX_INFERENCE_FAILED}: {exc}") from exc
        finally:
            pass

    def m_unload(self) -> bool:
        """Drop the session."""
        try:
            self.__m_session = None
            self.__m_input_names = ()
            self.__m_input_shapes = {}
            self.__m_output_names = ()
            return True
        except Exception:
            return False
        finally:
            pass
