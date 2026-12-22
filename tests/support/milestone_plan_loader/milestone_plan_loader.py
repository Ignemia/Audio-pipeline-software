"""Skip-aware resolver for planned classes/methods that exist only after a milestone lands."""

import importlib
from typing import Any, NoReturn

import pytest


class MilestonePlanLoader:
    """Return a planned symbol; a missing one fails the test once the milestone is implemented.

    Only a milestone outside IMPLEMENTED skips, so a lost export never hides as a skip.
    """

    IMPLEMENTED: frozenset[str] = frozenset({"M10", "M16"})

    @staticmethod
    def s_Missing(milestone: str, what: str) -> NoReturn:
        """Fail for an implemented milestone, skip for a planned one."""
        try:
            if milestone in MilestonePlanLoader.IMPLEMENTED:
                pytest.fail(f"{milestone} is implemented but {what} is missing")
            pytest.skip(f"{milestone} not implemented yet: {what}")
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Require(milestone: str, module_path: str, name: str) -> Any:
        """Import module_path and return attribute name; see s_Missing when absent."""
        try:
            try:
                module = importlib.import_module(module_path)
            except ModuleNotFoundError as exc:
                MilestonePlanLoader.s_Missing(milestone, f"module {module_path} ({exc.name})")
            found = getattr(module, name, None)
            if found is None:
                MilestonePlanLoader.s_Missing(milestone, f"{module_path}.{name}")
            return found
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_RequireMethod(milestone: str, owner: type, method_name: str) -> bool:
        """Require that owner defines method_name (planned edit to an existing class)."""
        try:
            if getattr(owner, method_name, None) is None:
                MilestonePlanLoader.s_Missing(milestone, f"{owner.__name__}.{method_name}")
            return True
        except Exception:
            raise
        finally:
            pass
