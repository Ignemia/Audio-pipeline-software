"""Lazy onnxruntime session wrapper: CI and the core need no onnxruntime (plan C8)."""

import importlib
import importlib.util
from typing import Any

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_inference.enums import InferenceDevice
from src.dsp_inference.inference_constants import InferenceConstants as C


class OnnxSessionHost:
    """Single-threaded sequential inference session, on the CPU or one DirectML adapter."""

    def __init__(self) -> None:
        """Start without a session."""
        try:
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
            return importlib.util.find_spec(C.ONNX_MODULE) is not None
        except Exception:
            return False
        finally:
            pass

    def m_load(
        self,
        model_path: str,
        device: InferenceDevice = InferenceDevice.CPU,
        adapter_index: int = 0,
    ) -> ServiceResult[bool]:
        """Create a session on the device; errors are returned, never raised."""
        try:
            if not OnnxSessionHost.s_IsRuntimeAvailable():
                return ServiceResult.s_Err(C.MSG_ONNX_MISSING, StatusCode.ERROR, False)
            ort = importlib.import_module(C.ONNX_MODULE)
            options = ort.SessionOptions()
            options.intra_op_num_threads = 1
            options.inter_op_num_threads = 1
            options.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
            options.enable_cpu_mem_arena = False
            providers: list[Any] = [C.CPU_PROVIDER]
            if device == InferenceDevice.DIRECTML:
                if C.DML_PROVIDER not in ort.get_available_providers():
                    return ServiceResult.s_Err(C.MSG_DML_MISSING, StatusCode.ERROR, False)
                options.enable_mem_pattern = False
                providers = [(C.DML_PROVIDER, {"device_id": adapter_index}), C.CPU_PROVIDER]
            session = ort.InferenceSession(model_path, sess_options=options, providers=providers)
            if device == InferenceDevice.DIRECTML and session.get_providers()[0] != C.DML_PROVIDER:
                return ServiceResult.s_Err(C.MSG_DML_INACTIVE, StatusCode.ERROR, False)
            self.__m_session = session
            self.__m_input_names = tuple(node.name for node in session.get_inputs())
            self.__m_input_shapes = {
                node.name: tuple(dim if isinstance(dim, int) else 1 for dim in node.shape)
                for node in session.get_inputs()
            }
            self.__m_output_names = tuple(node.name for node in session.get_outputs())
            return ServiceResult.s_Ok(True, C.MSG_ONNX_LOADED)
        except Exception as exc:
            self.__m_session = None
            self.__m_input_names = ()
            return ServiceResult.s_Err(f"ONNX load failed: {exc}", StatusCode.ERROR, False)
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
                raise RuntimeError("ONNX session not loaded")
            return list(self.__m_session.run(None, feeds))
        except Exception as exc:
            raise RuntimeError(f"ONNX inference failed: {exc}") from exc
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
