"""WindowsMlCatalog and the NPU installer with scripted packages; nothing is downloaded."""

import re
import sys
from types import SimpleNamespace
from typing import Any
from unittest.mock import Mock

import pytest

from src.common import RepositoryRoot
from src.dsp_core import ServiceResult, StatusCode
from src.dsp_inference import (
    InferenceConstants,
    InferenceDevice,
    InferenceDeviceInfo,
    NpuProbe,
    OnnxSessionHost,
    WindowsMlCatalog,
)
from tests.support.stub_device_catalog import StubDeviceCatalog
from tools.npu_runtime.npu_runtime_installer import NpuRuntimeInstaller

PART: str = "OpenVINOExecutionProvider"


class TestWindowsMlCatalog:
    """The fake package offers Intel's part in a chosen state."""

    def m_make(self, patch: pytest.MonkeyPatch, state: str) -> WindowsMlCatalog:
        """Build the catalog around the fake package."""
        try:
            patch.setattr(WindowsMlCatalog, "_WindowsMlCatalog__m_session", None)
            patch.setattr(WindowsMlCatalog, "_WindowsMlCatalog__m_registered", set())
            self.m_downloads: int = 0
            part = SimpleNamespace(
                name=PART,
                ready_state=state,
                library_path="C:/part.dll",
                ensure_ready_async=lambda: SimpleNamespace(get=self.m_ensure),
            )
            providers = SimpleNamespace(find_all_providers=lambda: [part])
            package = SimpleNamespace(
                ExecutionProviderCatalog=SimpleNamespace(get_default=lambda: providers),
                ExecutionProviderReadyState=SimpleNamespace(NOT_PRESENT="absent"),
                ExecutionProviderReadyResultState=SimpleNamespace(SUCCESS="ok"),
                InitializeOptions=SimpleNamespace(NONE=0),
                initialize=lambda **_: SimpleNamespace(__enter__=lambda: None),
            )
            return WindowsMlCatalog(importer=lambda _: package)
        except Exception:
            raise
        finally:
            pass

    def m_ensure(self) -> Any:
        """Count the request."""
        try:
            self.m_downloads += 1
            return SimpleNamespace(status="ok")
        except Exception:
            raise
        finally:
            pass

    def test_only_the_install_command_downloads(self) -> None:
        """T-16007-04: a start without the part reports it and downloads nothing."""
        try:
            with pytest.MonkeyPatch.context() as patch:
                catalog = self.m_make(patch, "absent")
                missing = catalog.m_find(PART)
                assert missing.m_is_err() and missing.m_get_message() and self.m_downloads == 0
                assert catalog.m_install(PART).m_is_ok() and self.m_downloads == 1
                assert catalog.m_install("OtherProvider").m_is_err()
        except Exception:
            raise
        finally:
            pass

    def test_looking_for_a_part_changes_nothing(self) -> None:
        """A part that is here is reported without being made ready for this process."""
        try:
            with pytest.MonkeyPatch.context() as patch:
                catalog = self.m_make(patch, "ready")
                assert catalog.m_find(PART).m_is_ok() and self.m_downloads == 0
        except Exception:
            raise
        finally:
            pass

    def test_part_is_registered_once(self) -> None:
        """onnxruntime refuses a second registration of the same name."""
        try:
            calls: list[tuple[str, str]] = []
            ort = SimpleNamespace(
                register_execution_provider_library=lambda name, path: calls.append((name, path))
            )
            with pytest.MonkeyPatch.context() as patch:
                catalog = self.m_make(patch, "ready")
                assert catalog.m_register(PART, ort).m_is_ok()
                assert catalog.m_register(PART, ort).m_is_ok()
            assert calls == [(PART, "C:/part.dll")]
        except Exception:
            raise
        finally:
            pass

    def test_session_host_asks_the_given_catalog_for_the_npu(self) -> None:
        """Without the part the NPU load fails with the catalog's reason."""
        try:
            winml = Mock()
            winml.m_register.return_value = ServiceResult.s_Err("no part", StatusCode.ERROR)
            npu = InferenceDeviceInfo(InferenceDevice.NPU, "npu", "NPU")
            loaded = OnnxSessionHost(winml).m_load("model.onnx", npu)
            assert loaded.m_is_err() and loaded.m_get_message() == "no part"
        except Exception:
            raise
        finally:
            pass

    def test_npu_requirements_keep_the_pinned_pair(self) -> None:
        """The Python bindings of the requirements are the ones the runtime pin belongs to."""
        try:
            lines = (RepositoryRoot.s_Find() / "requirements-npu.txt").read_text("utf-8")
            pins = re.findall(r"^wasdk-[^=]+==([\d.]+)", lines, re.MULTILINE)
            assert pins and set(pins) == {InferenceConstants.NPU_BINDINGS_VERSION}
            assert f"\n{InferenceConstants.NPU_PACKAGE}==" in lines
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("trouble", [1, OSError("pip is gone"), KeyboardInterrupt()])
    @pytest.mark.parametrize("is_online", [True, False])
    def test_installer_says_whether_the_packages_are_back(
        self, monkeypatch: pytest.MonkeyPatch, trouble: int | BaseException, is_online: bool
    ) -> None:
        """After a failed, broken or interrupted step; offline the repair command is named."""
        try:
            commands: list[str] = []
            monkeypatch.setattr(sys, "executable", "C:/my apps/python.exe")

            def run(command: list[str]) -> int:
                """Fail in the middle of the swap, and offline while putting it back."""
                commands.append(" ".join(command))
                if commands[-1].endswith("requirements-npu.lock"):
                    if isinstance(trouble, BaseException):
                        raise trouble
                    return trouble
                return int(commands[-1].endswith("requirements.lock") and not is_online)

            probe = NpuProbe(lambda: (StubDeviceCatalog.INTEL_NPU,))
            result = NpuRuntimeInstaller(probe, run).m_install()
            assert result.m_is_err() and commands[-1].endswith("requirements.lock")
            message = result.m_get_message()
            assert (NpuRuntimeInstaller.MSG_RESTORED in message) is is_online
            repair = '& "C:/my apps/python.exe" -m pip install --require-hashes -r '
            assert (repair in message) is not is_online
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("failing", "is_installed"),
        [
            ("", True),  # everything works
            ("winget", True),  # winget also fails when the runtime is already installed
            (NpuRuntimeInstaller.PART_SCRIPT, False),  # Intel's part is refused at the end
        ],
    )
    def test_installer_keeps_the_new_packages_only_when_the_checked_steps_pass(
        self, failing: str, is_installed: bool
    ) -> None:
        """The normal packages come back after a failed last step and after nothing else."""
        try:
            commands: list[str] = []

            def run(command: list[str]) -> int:
                """Record the command; fail the step under test."""
                try:
                    commands.append(" ".join(command).replace("\\", "/"))
                    return int(bool(failing) and failing in commands[-1])
                except Exception:
                    raise
                finally:
                    pass

            probe = NpuProbe(lambda: (StubDeviceCatalog.INTEL_NPU,))
            installer = NpuRuntimeInstaller(probe, run)
            assert installer.m_install().m_is_ok() is is_installed
            steps = len(installer.m_get_steps())
            assert any(NpuRuntimeInstaller.PART_SCRIPT in command for command in commands)
            restored = [one for one in commands[steps:] if one.endswith("requirements.lock")]
            assert bool(restored) is not is_installed
            assert (len(commands) == steps) is is_installed
        except Exception:
            raise
        finally:
            pass

    def test_installer_restores_the_normal_packages(self) -> None:
        """A failed step puts requirements.lock back; without an NPU nothing runs at all."""
        try:
            commands: list[str] = []

            def run(command: list[str]) -> int:
                """Record the command; fail the install of the NPU requirements."""
                text = " ".join(command)
                commands.append(text)
                return 1 if "requirements-npu.lock" in text else 0

            probe = NpuProbe(lambda: (StubDeviceCatalog.INTEL_NPU,))
            assert NpuRuntimeInstaller(probe, run).m_install().m_is_err()
            assert commands[-1].endswith("requirements.lock")
            commands.clear()
            assert NpuRuntimeInstaller(NpuProbe(lambda: ()), run).m_install().m_is_err()
            assert commands == []
        except Exception:
            raise
        finally:
            pass
