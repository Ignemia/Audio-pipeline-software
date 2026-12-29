"""Sessions on a graphics card and on the NPU, with a scripted onnxruntime."""

import importlib.machinery
import sys
import types
from pathlib import Path
from unittest.mock import Mock

import pytest

from src.dsp_core import ServiceResult
from src.dsp_inference import (
    InferenceConstants,
    InferenceDevice,
    InferenceDeviceInfo,
    OnnxSessionHost,
    WindowsMlCatalog,
)

CARD = InferenceDeviceInfo(InferenceDevice.DIRECTML, "gpu-second", "Card", index=1)
NPU = InferenceDeviceInfo(InferenceDevice.NPU, "npu", "NPU")


class TestOnnxSessionDevices:
    """A silent fall back to the processor is refused."""

    @staticmethod
    def c_Runtime(monkeypatch: pytest.MonkeyPatch, providers: list[str]) -> Mock:
        """Install a runtime offering providers; its sessions run on the first one."""
        try:
            runtime = Mock()
            runtime.get_available_providers.return_value = providers
            session = runtime.InferenceSession.return_value
            session.get_providers.return_value = providers
            session.get_inputs.return_value = []
            session.get_outputs.return_value = []
            npu = Mock(ep_name=InferenceConstants.OPENVINO_PROVIDER)
            npu.device.type = runtime.OrtHardwareDeviceType.NPU
            runtime.get_ep_devices.return_value = [npu]
            module = types.ModuleType(InferenceConstants.ONNX_MODULE)
            module.__spec__ = importlib.machinery.ModuleSpec(module.__name__, None)
            for name in (
                "SessionOptions",
                "ExecutionMode",
                "InferenceSession",
                "OrtHardwareDeviceType",
                "get_available_providers",
                "get_ep_devices",
            ):
                setattr(module, name, getattr(runtime, name))
            monkeypatch.setitem(sys.modules, InferenceConstants.ONNX_MODULE, module)
            return runtime
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Host() -> OnnxSessionHost:
        """A host whose Windows ML part is ready."""
        try:
            winml = Mock(spec=WindowsMlCatalog)
            winml.m_register.return_value = ServiceResult.s_Ok(True, "")
            return OnnxSessionHost(winml)
        except Exception:
            raise
        finally:
            pass

    def test_a_graphics_card_is_asked_for_by_its_number(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """DirectML gets the device number and no memory pattern."""
        try:
            providers = [InferenceConstants.DML_PROVIDER, InferenceConstants.CPU_PROVIDER]
            runtime = self.c_Runtime(monkeypatch, providers)
            host = self.c_Host()
            assert host.m_load("model.onnx", CARD).m_is_ok()
            asked = runtime.InferenceSession.call_args.kwargs["providers"]
            assert asked == [
                (InferenceConstants.DML_PROVIDER, {"device_id": 1}),
                InferenceConstants.CPU_PROVIDER,
            ]
            assert runtime.SessionOptions.return_value.enable_mem_pattern is False
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("offered", "active", "message"),
        [
            (["CPUExecutionProvider"], None, InferenceConstants.MSG_DML_MISSING),
            (
                ["DmlExecutionProvider", "CPUExecutionProvider"],
                ["CPUExecutionProvider"],
                InferenceConstants.MSG_DML_INACTIVE,
            ),
        ],
    )
    def test_a_card_that_would_not_be_used_is_an_error(
        self,
        monkeypatch: pytest.MonkeyPatch,
        offered: list[str],
        active: list[str] | None,
        message: str,
    ) -> None:
        """A missing provider and one the session did not take both refuse the load."""
        try:
            runtime = self.c_Runtime(monkeypatch, offered)
            if active is not None:
                runtime.InferenceSession.return_value.get_providers.return_value = active
            host = self.c_Host()
            result = host.m_load("model.onnx", CARD)
            assert result.m_is_err() and result.m_get_message() == message
            assert not host.m_is_loaded()
            assert runtime.InferenceSession.call_count == (0 if active is None else 1)
        except Exception:
            raise
        finally:
            pass

    def test_the_npu_session_allows_no_processor_fallback(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        """The NPU device is added and falling back is switched off; no NPU is an error."""
        try:
            runtime = self.c_Runtime(monkeypatch, [InferenceConstants.CPU_PROVIDER])
            options = runtime.SessionOptions.return_value
            model = str(tmp_path / "model.onnx")
            assert self.c_Host().m_load(model, NPU).m_is_ok()
            options.add_session_config_entry.assert_called_once_with(
                InferenceConstants.NO_CPU_FALLBACK_KEY, "1"
            )
            added = options.add_provider_for_devices.call_args.args[0]
            assert added == runtime.get_ep_devices.return_value
            runtime.get_ep_devices.return_value = []
            refused = self.c_Host().m_load(model, NPU)
            assert refused.m_get_message() == InferenceConstants.MSG_NPU_MISSING
            assert runtime.InferenceSession.call_count == 1
        except Exception:
            raise
        finally:
            pass

    def test_a_model_with_other_tensors_is_not_kept(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The session opens, the names do not fit: unloaded, with the caller's message."""
        try:
            runtime = self.c_Runtime(monkeypatch, [InferenceConstants.CPU_PROVIDER])
            tensor = Mock(shape=[1, 2])
            tensor.name = "audio"
            runtime.InferenceSession.return_value.get_inputs.return_value = [tensor]
            host = self.c_Host()
            result = host.m_load_checked(
                "model.onnx", lambda: "state" in host.m_get_input_names(), "wrong model"
            )
            assert result.m_is_err() and result.m_get_message() == "wrong model"
            assert not host.m_is_loaded() and host.m_get_input_names() == ()
        except Exception:
            raise
        finally:
            pass
