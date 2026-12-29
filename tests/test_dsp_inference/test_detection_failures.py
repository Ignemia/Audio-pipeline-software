"""A hardware detection that fails is logged, so that it differs from "none there"."""

import importlib
import sys
from unittest.mock import Mock

import pytest

from src.dsp_core import DspLog
from src.dsp_inference import (
    InferenceConstants,
    InferenceDeviceCatalog,
    NpuProbe,
)


class TestDetectionFailures:
    """The Windows calls are replaced."""

    READ_REGISTRY = staticmethod(NpuProbe.c_ReadRegistry)  # before the tests' own answer

    @pytest.mark.parametrize(("error", "logged"), [(PermissionError, 1), (FileNotFoundError, 0)])
    def test_npu_registry_failure_is_logged_but_absence_is_not(
        self, monkeypatch: pytest.MonkeyPatch, error: type[Exception], logged: int
    ) -> None:
        """A missing registry class means there is no NPU."""
        try:
            warning = Mock(return_value=True)
            registry = Mock()
            registry.OpenKey.side_effect = error("registry")
            monkeypatch.setattr(sys, "platform", "win32")
            monkeypatch.setattr(importlib, "import_module", Mock(return_value=registry))
            monkeypatch.setattr(DspLog, "s_Warning", warning)
            assert self.READ_REGISTRY() == ()
            assert warning.call_count == logged
        except Exception:
            raise
        finally:
            pass

    def test_failed_device_list_is_logged(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """The catalog still offers the processor and says why the rest is missing."""
        try:
            warning = Mock(return_value=True)
            monkeypatch.setattr(DspLog, "s_Warning", warning)
            adapters = Mock()
            adapters.m_list_adapters.side_effect = OSError("driver gone")
            npu = Mock()
            npu.m_find_name.return_value = ""
            found = InferenceDeviceCatalog(adapters, npu, is_apple=False).m_list()
            assert [item.m_name for item in found] == [InferenceConstants.NAME_PROCESSOR]
            assert warning.call_args.kwargs["error"] == "driver gone"
        except Exception:
            raise
        finally:
            pass
