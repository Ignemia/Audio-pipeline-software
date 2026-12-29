"""OptionalModuleHost keeps packages lazy: a missing one is an ERROR result, not an import error."""

import pytest

from tools.vad_training.optional_module_host import OptionalModuleHost


class TestOptionalModuleHost:
    """Facade behaviour with and without the module installed."""

    def test_missing_torch_returns_error_result(self) -> None:
        """An uninstalled module yields an ERROR result (CI has no torch)."""
        try:
            host = OptionalModuleHost()
            res = host.m_get_module("definitely_not_a_real_module_xyz")
            assert res.m_is_err() and res.m_get_data() is None
            assert not host.m_is_available("definitely_not_a_real_module_xyz")
            with pytest.raises(RuntimeError):
                host.m_require("definitely_not_a_real_module_xyz")
        except Exception:
            raise
        finally:
            pass

    def test_installed_module_is_imported_once(self) -> None:
        """A present module is cached and returned."""
        try:
            host = OptionalModuleHost()
            first = host.m_get_module("json").m_get_data()
            assert first is not None and host.m_get_module("json").m_get_data() is first
            assert host.m_require("json") is first
        except Exception:
            raise
        finally:
            pass
