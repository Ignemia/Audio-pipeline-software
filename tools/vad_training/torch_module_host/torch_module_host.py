"""Single lazy-import facade for torch (decision Q3): CI type-checks the tools without torch."""

import importlib
import importlib.util
from typing import Any

from src.dsp_core import ServiceResult, StatusCode


class TorchModuleHost:
    """Imports a module by name on first use and caches it; missing modules are ERROR results."""

    def __init__(self) -> None:
        """Start with an empty module cache."""
        try:
            self.__m_modules: dict[str, Any] = {}
        except Exception as exc:
            raise RuntimeError("Failed to initialize TorchModuleHost") from exc
        finally:
            pass

    def m_is_available(self, name: str) -> bool:
        """Return True when the module can be found without importing it."""
        try:
            return importlib.util.find_spec(name) is not None
        except Exception:
            return False
        finally:
            pass

    def m_get_module(self, name: str) -> ServiceResult[Any]:
        """Import (once) and return the module, or an ERROR result when it is unavailable."""
        try:
            cached = self.__m_modules.get(name)
            if cached is not None:
                return ServiceResult.s_Ok(cached, name)
            if not self.m_is_available(name):
                return ServiceResult.s_Err(
                    f"Module '{name}' is not installed (training venv only)", StatusCode.ERROR
                )
            module = importlib.import_module(name)
            self.__m_modules[name] = module
            return ServiceResult.s_Ok(module, name)
        except Exception as exc:
            return ServiceResult.s_Err(f"Import of '{name}' failed: {exc}", StatusCode.ERROR)
        finally:
            pass

    def m_require(self, name: str) -> Any:
        """Return the imported module or raise RuntimeError (code paths past the build check)."""
        try:
            res = self.m_get_module(name)
            module = res.m_get_data()
            if res.m_is_err() or module is None:
                raise RuntimeError(res.m_get_message())
            return module
        except RuntimeError:
            raise
        except Exception as exc:
            raise RuntimeError(f"Module '{name}' unavailable: {exc}") from exc
        finally:
            pass
