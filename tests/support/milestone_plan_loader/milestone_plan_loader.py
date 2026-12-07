"""Skip-aware resolver for planned classes/methods that exist only after a milestone lands."""

import importlib
from typing import Any

import pytest


class MilestonePlanLoader:
    """Return a planned symbol, or skip the test while the milestone is not implemented."""

    @staticmethod
    def s_Require(milestone: str, module_path: str, name: str) -> Any:
        """Import module_path and return attribute name; pytest.skip when absent."""
        try:
            try:
                module = importlib.import_module(module_path)
            except ModuleNotFoundError as exc:
                pytest.skip(f"{milestone} not implemented yet: module {module_path} ({exc.name})")
            found = getattr(module, name, None)
            if found is None:
                pytest.skip(f"{milestone} not implemented yet: {module_path}.{name}")
            return found
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_RequireMethod(milestone: str, owner: type, method_name: str) -> bool:
        """Skip unless owner already defines method_name (planned edit to an existing class)."""
        try:
            if getattr(owner, method_name, None) is None:
                pytest.skip(f"{milestone} not implemented yet: {owner.__name__}.{method_name}")
            return True
        except Exception:
            raise
        finally:
            pass
