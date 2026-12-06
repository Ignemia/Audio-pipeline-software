"""Skip-aware resolver for M13 classes that exist only after the plan is implemented."""

import importlib
from typing import Any

import pytest


class M13PlanLoader:
    """Return a class/attribute from a module, or skip the test while M13 is not implemented."""

    @staticmethod
    def s_Require(module_path: str, name: str) -> Any:
        """Import module_path and return attribute name; pytest.skip when absent."""
        try:
            try:
                module = importlib.import_module(module_path)
            except ModuleNotFoundError as exc:
                pytest.skip(f"M13 not implemented yet: module {module_path} ({exc.name})")
            found = getattr(module, name, None)
            if found is None:
                pytest.skip(f"M13 not implemented yet: {module_path}.{name}")
            return found
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_IsAvailable(module_path: str, name: str) -> bool:
        """Return True when module_path exports name (never skips)."""
        try:
            try:
                module = importlib.import_module(module_path)
            except ModuleNotFoundError:
                return False
            return getattr(module, name, None) is not None
        except Exception:
            return False
        finally:
            pass
