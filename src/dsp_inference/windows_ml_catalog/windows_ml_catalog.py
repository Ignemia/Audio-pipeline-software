"""Hardware parts (Intel, AMD, NVIDIA) that Windows ML downloads and keeps up to date."""

import importlib
import importlib.util
from collections.abc import Callable
from typing import Any, ClassVar

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_inference.inference_constants import InferenceConstants


class WindowsMlCatalog:
    """Needs the optional packages of requirements-npu.txt; without them nothing is found."""

    __m_session: ClassVar[Any] = None
    __m_registered: ClassVar[set[str]] = set()

    def __init__(self, importer: Callable[[str], Any] | None = None) -> None:
        """importer replaces importlib.import_module in tests."""
        try:
            self.__m_import: Callable[[str], Any] = importer or importlib.import_module
        except Exception as exc:
            raise RuntimeError("Failed to initialize WindowsMlCatalog") from exc
        finally:
            pass

    @staticmethod
    def s_IsInstalled() -> bool:
        """Return True when the optional packages are there."""
        try:
            return importlib.util.find_spec(InferenceConstants.WINML_MODULE) is not None
        except Exception:
            return False
        finally:
            pass

    def __m_open(self) -> Any:
        """Connect to the Windows App SDK once per process and return the catalog."""
        try:
            if WindowsMlCatalog.__m_session is None:
                bootstrap = self.__m_import(InferenceConstants.WINML_BOOTSTRAP_MODULE)
                session = bootstrap.initialize(options=bootstrap.InitializeOptions.NONE)
                session.__enter__()  # kept open until the process ends
                WindowsMlCatalog.__m_session = session
            return self.__m_import(InferenceConstants.WINML_MODULE)
        except Exception as exc:
            raise RuntimeError(f"{InferenceConstants.MSG_WINML_MISSING}: {exc}") from exc
        finally:
            pass

    def __m_part(self, name: str) -> ServiceResult[Any]:
        """Return Windows' entry for a part, downloaded or not; changes nothing."""
        try:
            winml = self.__m_open()
            providers = winml.ExecutionProviderCatalog.get_default().find_all_providers()
            part = next((item for item in providers if item.name == name), None)
            if part is None:
                return ServiceResult.s_Err(
                    InferenceConstants.MSG_WINML_UNSUPPORTED, StatusCode.ERROR
                )
            return ServiceResult.s_Ok(part, "")
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR)
        finally:
            pass

    def __m_make_ready(self, part: Any) -> ServiceResult[str]:
        """Let Windows prepare a part for this process (it downloads a missing one).

        Returns the path of the part's library.
        """
        try:
            winml = self.__m_open()
            result = part.ensure_ready_async().get()
            if result.status != winml.ExecutionProviderReadyResultState.SUCCESS:
                return ServiceResult.s_Err(
                    InferenceConstants.MSG_WINML_FAILED, StatusCode.ERROR, ""
                )
            return ServiceResult.s_Ok(str(part.library_path), "")
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, "")
        finally:
            pass

    def m_find(self, name: str) -> ServiceResult[Any]:
        """Return a part that is already on this computer; changes nothing."""
        try:
            found = self.__m_part(name)
            if found.m_is_err():
                return found
            winml = self.__m_open()
            part = found.m_get_data()
            absent = winml.ExecutionProviderReadyState.NOT_PRESENT
            if part is None or part.ready_state == absent:
                return ServiceResult.s_Err(
                    InferenceConstants.MSG_WINML_NOT_DOWNLOADED, StatusCode.ERROR
                )
            return found
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR)
        finally:
            pass

    def m_install(self, name: str) -> ServiceResult[bool]:
        """Let Windows download a part. Only ever called because the user asked for it."""
        try:
            found = self.__m_part(name)
            if found.m_is_ok():
                found = self.__m_make_ready(found.m_get_data())
            if found.m_is_err():
                return ServiceResult.s_Err(found.m_get_message(), StatusCode.ERROR, False)
            return ServiceResult.s_Ok(True, InferenceConstants.MSG_WINML_READY)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass

    def m_register(self, name: str, ort: Any) -> ServiceResult[bool]:
        """Make a part known to onnxruntime, once per process."""
        try:
            if name in WindowsMlCatalog.__m_registered:
                return ServiceResult.s_Ok(True, "")
            found = self.m_find(name)
            if found.m_is_ok():
                found = self.__m_make_ready(found.m_get_data())
            if found.m_is_err():
                return ServiceResult.s_Err(found.m_get_message(), StatusCode.ERROR, False)
            ort.register_execution_provider_library(name, str(found.m_get_data()))
            WindowsMlCatalog.__m_registered.add(name)
            return ServiceResult.s_Ok(True, "")
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass
