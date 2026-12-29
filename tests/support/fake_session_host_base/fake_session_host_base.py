"""Loaded state shared by the model session stand-ins, behaving like OnnxSessionHost."""

from abc import ABC, abstractmethod
from typing import Any

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_inference import OnnxSessionHost
from src.dsp_inference.inference_constants import InferenceConstants


class FakeSessionHostBase(OnnxSessionHost, ABC):
    """Before m_load and after m_unload: no names, no shapes, and m_run raises."""

    def __init__(self) -> None:
        """Start without a session."""
        try:
            super().__init__()
            self.m_loaded: bool = False
            self.m_can_load: bool = True
            self.m_device_seen: object = None
        except Exception:
            raise
        finally:
            pass

    def m_load(
        self,
        model_path: str,
        device: object = None,
    ) -> ServiceResult[bool]:
        """Open the pretend session and remember where; refused while m_can_load is False."""
        try:
            self.m_device_seen = device
            self.m_loaded = self.m_can_load
            if not self.m_can_load:
                return ServiceResult.s_Err("scripted load failure", StatusCode.ERROR, False)
            return ServiceResult.s_Ok(True, model_path)
        except Exception:
            raise
        finally:
            pass

    def m_is_loaded(self) -> bool:
        """Return True between m_load and m_unload."""
        try:
            return self.m_loaded
        except Exception:
            raise
        finally:
            pass

    def m_get_input_names(self) -> tuple[str, ...]:
        """Return the input names, empty when not loaded."""
        try:
            return self.m_script_input_names() if self.m_loaded else ()
        except Exception:
            raise
        finally:
            pass

    def m_get_input_shape(self, name: str) -> tuple[int, ...]:
        """Return the shape of an input, empty when not loaded or unknown."""
        try:
            return self.m_script_input_shape(name) if self.m_loaded else ()
        except Exception:
            raise
        finally:
            pass

    def m_get_output_names(self) -> tuple[str, ...]:
        """Return the output names, empty when not loaded."""
        try:
            return self.m_script_output_names() if self.m_loaded else ()
        except Exception:
            raise
        finally:
            pass

    def m_get_metadata(self) -> dict[str, str]:
        """Return the model metadata, empty when not loaded."""
        try:
            return self.m_script_metadata() if self.m_loaded else {}
        except Exception:
            raise
        finally:
            pass

    def m_run(self, feeds: dict[str, Any]) -> list[Any]:
        """Run the script; raises when not loaded."""
        try:
            if not self.m_loaded:
                raise RuntimeError(
                    f"{InferenceConstants.MSG_ONNX_INFERENCE_FAILED}: "
                    f"{InferenceConstants.MSG_ONNX_NOT_LOADED}"
                )
            return self.m_script_run(feeds)
        except Exception:
            raise
        finally:
            pass

    def m_unload(self) -> bool:
        """Drop the pretend session."""
        try:
            self.m_loaded = False
            return True
        except Exception:
            raise
        finally:
            pass

    @abstractmethod
    def m_script_input_names(self) -> tuple[str, ...]:
        """Input names of the loaded model."""
        ...

    @abstractmethod
    def m_script_run(self, feeds: dict[str, Any]) -> list[Any]:
        """Outputs of one inference."""
        ...

    def m_script_input_shape(self, name: str) -> tuple[int, ...]:
        """Shape of an input; unknown unless a model says otherwise."""
        try:
            _ = name
            return ()
        except Exception:
            raise
        finally:
            pass

    def m_script_output_names(self) -> tuple[str, ...]:
        """Output names; none unless a model says otherwise."""
        try:
            return ()
        except Exception:
            raise
        finally:
            pass

    def m_script_metadata(self) -> dict[str, str]:
        """Model metadata; none unless a model says otherwise."""
        try:
            return {}
        except Exception:
            raise
        finally:
            pass
