"""Swap in Microsoft's Windows ML packages and fetch Intel's NPU part (user command only)."""

import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

from src.common import RepositoryRoot, ServiceActionCli, VisibleCommandRunner
from src.dsp_core import ServiceResult, StatusCode
from src.dsp_inference import InferenceConstants, NpuProbe
from tools.runtime_install.runtime_install_steps import RuntimeInstallSteps


class NpuRuntimeInstaller:
    """Not tried on real hardware yet; when a step fails, the normal packages come back."""

    TOOL: str = "npu_runtime"
    SHOWN_COMMAND_WORDS: int = 4  # how much of a failed command the message repeats
    MSG_NO_NPU: str = "No supported NPU found (Intel Core Ultra 200 or newer is needed)"
    MSG_TERMS: str = (
        "Windows now downloads Intel's OpenVINO part. Its licence terms are listed at "
        f"{InferenceConstants.NPU_TERMS_URL}"
    )
    MSG_RESTORED: str = "the normal packages were put back"
    MSG_NOT_RESTORED: str = (
        "the normal packages could not be put back, so noise removal and the speech model cannot "
        "run. Repair it in PowerShell with: & {command}"
    )
    MSG_INTERRUPTED: str = "stopped by the user"
    MSG_REMOVED: str = "NPU support removed"
    PART_SCRIPT: str = "tools/npu_runtime/npu_part_installer/__init__.py"

    def __init__(
        self,
        probe: NpuProbe | None = None,
        run_command: Callable[[list[str]], int] | None = None,
    ) -> None:
        """probe and run_command are replaced in tests."""
        try:
            self.__m_probe: NpuProbe = probe or NpuProbe()
            self.__m_run: Callable[[list[str]], int] = run_command or VisibleCommandRunner.s_Run
            self.__m_root: Path = RepositoryRoot.s_Find()
        except Exception as exc:
            raise RuntimeError("Failed to initialize NpuRuntimeInstaller") from exc
        finally:
            pass

    def __m_install_step(self, lock: str) -> list[str]:
        """Return the command that installs a lock file, refusing unknown checksums."""
        try:
            return self.__m_pip("install", "--require-hashes", "-r", str(self.__m_root / lock))
        except Exception:
            return []
        finally:
            pass

    def __m_pip(self, *arguments: str) -> list[str]:
        """Return a pip command of this interpreter."""
        try:
            return RuntimeInstallSteps.s_Pip(sys.executable, *arguments)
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
                    InferenceConstants.NPU_RUNTIME_ID,
                    "-v",
                    InferenceConstants.NPU_RUNTIME_VERSION,
                    "--accept-package-agreements",
                    "--accept-source-agreements",
                ],
                self.__m_pip("uninstall", "-y", *InferenceConstants.NPU_REPLACED_PACKAGES),
                self.__m_install_step(InferenceConstants.NPU_LOCK_FILE),
                [
                    sys.executable,
                    str(self.__m_root / self.PART_SCRIPT),
                    InferenceConstants.OPENVINO_PROVIDER,
                ],
            ]
        except Exception:
            return []
        finally:
            pass

    def m_install(self) -> ServiceResult[bool]:
        """Install everything, or put the normal packages back, also after Ctrl+C."""
        is_swapping = False
        try:
            if not self.__m_probe.m_find_name():
                return ServiceResult.s_Err(self.MSG_NO_NPU, StatusCode.ERROR, False)
            print(self.MSG_TERMS)
            runtime_step, *checked_steps = self.m_get_steps()
            # winget also reports "already installed" as a failure; the last step decides.
            self.__m_run(runtime_step)
            is_swapping = True
            for command in checked_steps:
                if self.__m_run(command) != 0:
                    return self.__m_restore(" ".join(command[: self.SHOWN_COMMAND_WORDS]))
            return ServiceResult.s_Ok(True, InferenceConstants.MSG_WINML_READY)
        except (Exception, KeyboardInterrupt) as exc:
            reason = str(exc) or self.MSG_INTERRUPTED
            if is_swapping:
                return self.__m_restore(reason)
            message = f"{RuntimeInstallSteps.MSG_STEP_FAILED}: {reason}"
            return ServiceResult.s_Err(message, StatusCode.ERROR, False)
        finally:
            pass

    def __m_restore(self, reason: str) -> ServiceResult[bool]:
        """Put the normal packages back; the error says whether that worked, or how to do it."""
        try:
            outcome = self.MSG_RESTORED
            if self.m_remove().m_is_err():
                normal = self.__m_install_step(InferenceConstants.APP_LOCK_FILE)
                command = subprocess.list2cmdline(normal)  # quotes its paths
                outcome = self.MSG_NOT_RESTORED.format(command=command)
            message = f"{RuntimeInstallSteps.MSG_STEP_FAILED}: {reason}; {outcome}"
            return ServiceResult.s_Err(message, StatusCode.ERROR, False)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass

    def m_remove(self) -> ServiceResult[bool]:
        """Return to the packages of requirements.lock."""
        try:
            self.__m_run(self.__m_pip("uninstall", "-y", InferenceConstants.NPU_PACKAGE))
            if self.__m_run(self.__m_install_step(InferenceConstants.APP_LOCK_FILE)) != 0:
                message = RuntimeInstallSteps.MSG_STEP_FAILED
                return ServiceResult.s_Err(message, StatusCode.ERROR, False)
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
            actions = {"install": installer.m_install, "remove": installer.m_remove}
            return ServiceActionCli.s_Main(argv, NpuRuntimeInstaller.TOOL, actions)
        except Exception as exc:
            print(f"NPU runtime command failed: {exc}", file=sys.stderr)
            return 1
        finally:
            pass
