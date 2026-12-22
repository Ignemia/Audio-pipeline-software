"""Swap in Microsoft's Windows ML packages and fetch Intel's NPU part (user command only)."""

import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_inference import InferenceConstants as C
from src.dsp_inference import NpuProbe


class NpuRuntimeInstaller:
    """Not tried on real hardware yet; when a step fails, the normal packages come back."""

    ACTIONS: tuple[str, ...] = ("install", "remove")
    PACKAGES: tuple[str, ...] = ("onnxruntime-directml", "onnxruntime")
    NPU_PACKAGE: str = "onnxruntime-windowsml"
    RUNTIME_ID: str = "Microsoft.WindowsAppRuntime.2"
    RUNTIME_VERSION: str = "2.3.1"
    MSG_USAGE: str = "usage: npu_runtime install | remove"
    MSG_NO_NPU: str = "No supported NPU found (Intel Core Ultra 200 or newer is needed)"
    MSG_TERMS: str = (
        "Windows now downloads Intel's OpenVINO part. Its licence terms are listed at "
        "https://learn.microsoft.com/windows/ai/new-windows-ml/supported-execution-providers"
    )
    MSG_STEP_FAILED: str = "Installation step failed"
    MSG_RESTORED: str = "the normal packages were put back"
    MSG_REMOVED: str = "NPU support removed"
    FETCH: str = (
        "import sys; sys.path.insert(0, r'{root}'); "
        "from src.dsp_inference import InferenceConstants as C, WindowsMlCatalog; "
        "r = WindowsMlCatalog().m_install(C.OPENVINO_PROVIDER); print(r.m_get_message()); "
        "sys.exit(0 if r.m_is_ok() else 1)"
    )

    def __init__(
        self,
        probe: NpuProbe | None = None,
        run_command: Callable[[list[str]], int] | None = None,
    ) -> None:
        """probe and run_command are replaced in tests."""
        try:
            self.__m_probe: NpuProbe = probe or NpuProbe()
            self.__m_run: Callable[[list[str]], int] = run_command or NpuRuntimeInstaller.s_Run
            self.__m_root: Path = Path(__file__).resolve().parents[3]
        except Exception as exc:
            raise RuntimeError("Failed to initialize NpuRuntimeInstaller") from exc
        finally:
            pass

    @staticmethod
    def s_Run(command: list[str]) -> int:
        """Run a command with its output shown to the user."""
        try:
            return subprocess.call(command)
        except Exception as exc:
            print(f"{command[0]}: {exc}", file=sys.stderr)
            return 1
        finally:
            pass

    def __m_pip(self, *arguments: str) -> list[str]:
        """Return a pip command of this interpreter."""
        try:
            return [sys.executable, "-m", "pip", *arguments]
        except Exception:
            return []
        finally:
            pass

    def m_get_steps(self) -> list[list[str]]:
        """Return the install commands in order."""
        try:
            return [
                [
                    "winget",
                    "install",
                    "-e",
                    "--id",
                    self.RUNTIME_ID,
                    "-v",
                    self.RUNTIME_VERSION,
                    "--accept-package-agreements",
                    "--accept-source-agreements",
                ],
                self.__m_pip("uninstall", "-y", *self.PACKAGES),
                self.__m_pip("install", "-r", str(self.__m_root / "requirements-npu.txt")),
                [sys.executable, "-c", self.FETCH.format(root=self.__m_root)],
            ]
        except Exception:
            return []
        finally:
            pass

    def m_install(self) -> ServiceResult[bool]:
        """Install everything, or put the normal packages back."""
        try:
            if not self.__m_probe.m_find_name():
                return ServiceResult.s_Err(self.MSG_NO_NPU, StatusCode.ERROR, False)
            print(self.MSG_TERMS)
            for position, command in enumerate(self.m_get_steps()):
                code = self.__m_run(command)
                # winget also reports "already installed" as a failure; the last step decides.
                if code != 0 and position > 0:
                    self.m_remove()
                    return ServiceResult.s_Err(
                        f"{self.MSG_STEP_FAILED}: {' '.join(command[:4])}; {self.MSG_RESTORED}",
                        StatusCode.ERROR,
                        False,
                    )
            return ServiceResult.s_Ok(True, C.MSG_WINML_READY)
        except Exception as exc:
            return ServiceResult.s_Err(f"{self.MSG_STEP_FAILED}: {exc}", StatusCode.ERROR, False)
        finally:
            pass

    def m_remove(self) -> ServiceResult[bool]:
        """Return to the packages of requirements.txt."""
        try:
            self.__m_run(self.__m_pip("uninstall", "-y", self.NPU_PACKAGE))
            requirements = str(self.__m_root / "requirements.txt")
            code = self.__m_run(self.__m_pip("install", "-r", requirements))
            if code != 0:
                return ServiceResult.s_Err(self.MSG_STEP_FAILED, StatusCode.ERROR, False)
            return ServiceResult.s_Ok(True, self.MSG_REMOVED)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass

    @staticmethod
    def s_Main(argv: list[str]) -> int:
        """CLI entry point."""
        try:
            installer = NpuRuntimeInstaller()
            if len(argv) != 1 or argv[0] not in NpuRuntimeInstaller.ACTIONS:
                print(NpuRuntimeInstaller.MSG_USAGE, file=sys.stderr)
                return 1
            install = argv[0] == NpuRuntimeInstaller.ACTIONS[0]
            result = installer.m_install() if install else installer.m_remove()
            print(result.m_get_message())
            return 0 if result.m_is_ok() else 1
        except Exception as exc:
            print(f"NPU runtime command failed: {exc}", file=sys.stderr)
            return 1
        finally:
            pass
