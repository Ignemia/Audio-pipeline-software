"""Build .venv-inworld from locked packages and pinned weights (user command only, several GB)."""

import json
import shutil
import sys
from collections.abc import Callable

from src.common import (
    AtomicFileWriter,
    RepositoryRoot,
    VerifiedFileFetcher,
    VisibleCommandRunner,
)
from src.dsp_core import ServiceResult, StatusCode
from src.dsp_inference import InferenceConstants, InworldRuntimeLocator
from src.dsp_inference.inworld_child_main import InworldChildMain
from tools.inworld_runtime.i_runtime_installer import IRuntimeInstaller
from tools.runtime_install.runtime_install_steps import RuntimeInstallSteps


class InworldRuntimeInstaller(IRuntimeInstaller):
    """Every package and the weights are pinned and checked by checksum; removable."""

    SHOWN_COMMAND_WORDS: int = 5  # how much of a failed command the message repeats
    WEIGHTS_SCRIPT: str = "tools/inworld_runtime/inworld_weights_downloader/__init__.py"
    MSG_PLATFORM: str = "Inworld needs Windows with an NVIDIA card, or a Mac with an Apple chip"
    MSG_NO_GPU: str = "No NVIDIA graphics card found (nvidia-smi is missing)"
    MSG_NO_SPACE: str = (
        "Not enough free disk space "
        f"({InferenceConstants.INWORLD_REQUIRED_FREE_BYTES // (1 << 30)} GB needed)"
    )
    MSG_WEIGHTS: str = "Downloaded weights do not match the pinned SHA-256"
    MSG_NOT_STARTED_HINT: str = (
        " (the reason is in the lines above); the app uses DPDFNet until Inworld starts."
    )
    MSG_IN_USE_HINT: str = "; close Simply Voice, then remove Inworld again"
    MSG_INSTALL_IN_USE: str = "Inworld is in use; close Simply Voice, then install it again"

    def __init__(
        self,
        locator: InworldRuntimeLocator | None = None,
        run_command: Callable[[list[str], dict[str, str]], int] | None = None,
        opener: Callable[[str], bytes] | None = None,
    ) -> None:
        """run_command and opener are replaced in tests."""
        try:
            self.__m_locator: InworldRuntimeLocator = locator or InworldRuntimeLocator()
            self.__m_run: Callable[[list[str], dict[str, str]], int] = (
                run_command or VisibleCommandRunner.s_Run
            )
            self.__m_fetcher: VerifiedFileFetcher = VerifiedFileFetcher(opener)
        except Exception as exc:
            raise RuntimeError("Failed to initialize InworldRuntimeInstaller") from exc
        finally:
            pass

    def __m_is_in_use(self) -> bool:
        """Return True while the runtime's interpreter runs: Windows refuses to write it then."""
        try:
            python = self.__m_locator.m_python_path()
            if not python.is_file():
                return False
            with python.open("ab"):  # opened only; nothing is written
                return False
        except PermissionError:
            return True
        finally:
            pass

    def __m_precheck(self) -> ServiceResult[bool]:
        """Fail early on a wrong platform, no NVIDIA card, a runtime in use or a full disk."""
        try:
            if sys.platform != "win32":
                return ServiceResult.s_Err(self.MSG_PLATFORM, StatusCode.ERROR, False)
            if shutil.which("nvidia-smi") is None:
                return ServiceResult.s_Err(self.MSG_NO_GPU, StatusCode.ERROR, False)
            if self.__m_is_in_use():
                return ServiceResult.s_Err(self.MSG_INSTALL_IN_USE, StatusCode.ERROR, False)
            free = shutil.disk_usage(self.__m_locator.m_get_dir().parent).free
            # Only a complete install needs no room. A folder alone may be what a full disk left.
            report = self.__m_locator.m_probe().m_get_data()
            complete = report is not None and report.m_installed
            if free < InferenceConstants.INWORLD_REQUIRED_FREE_BYTES and not complete:
                return ServiceResult.s_Err(self.MSG_NO_SPACE, StatusCode.ERROR, False)
            return ServiceResult.s_Ok(True, "")
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass

    def m_get_steps(self) -> list[list[str]]:
        """Return the install commands in order."""
        try:
            runtime = self.__m_locator.m_get_dir()
            python = str(self.__m_locator.m_python_path())
            pip = RuntimeInstallSteps.s_Pip(python, "install", "--disable-pip-version-check")
            root = RepositoryRoot.s_Find()
            checked = [*pip, "--require-hashes", "-r"]
            package = (
                f"{InferenceConstants.INWORLD_PACKAGE_URL}"
                f"#sha256={InferenceConstants.INWORLD_PACKAGE_SHA256}"
            )
            download_weights = [
                python,
                str(root / self.WEIGHTS_SCRIPT),
                InferenceConstants.INWORLD_REPO_ID,
                InferenceConstants.INWORLD_WEIGHTS_FILE,
                InferenceConstants.INWORLD_WEIGHTS_REVISION,
            ]
            return [
                [sys.executable, "-m", "venv", str(runtime)],
                [*checked, str(root / InferenceConstants.PIP_LOCK_FILE)],
                [
                    *checked,
                    str(root / InferenceConstants.INWORLD_LOCK_FILE),
                    "--extra-index-url",
                    InferenceConstants.INWORLD_TORCH_INDEX,
                ],
                # Built with the locked build tools, so nothing unchecked is downloaded.
                [*pip, "--no-deps", "--no-build-isolation", package],
                download_weights,
            ]
        except Exception:
            return []
        finally:
            pass

    def m_install(self) -> ServiceResult[bool]:
        """Create the environment, fetch and check the weights, verify speed, write the stamp."""
        try:
            checked = self.__m_precheck()
            if checked.m_is_err():
                return checked
            runtime = self.__m_locator.m_get_dir()
            stamp = runtime / InferenceConstants.INWORLD_STAMP_FILE
            stamp.unlink(missing_ok=True)
            online = self.__m_locator.m_child_environment()
            online.pop(InferenceConstants.HF_OFFLINE_VARIABLE, None)
            for command in self.m_get_steps():
                if self.__m_run(command, online) != 0:
                    shown = " ".join(command[: self.SHOWN_COMMAND_WORDS])
                    return ServiceResult.s_Err(
                        f"{RuntimeInstallSteps.MSG_STEP_FAILED}: {shown}", StatusCode.ERROR, False
                    )
            if self.__m_locator.m_check_weights().m_is_err():
                return ServiceResult.s_Err(self.MSG_WEIGHTS, StatusCode.ERROR, False)
            licences = self.m_save_licences()
            if licences.m_is_err():
                return licences
            expected = json.dumps(InworldRuntimeLocator.s_ExpectedStamp(), indent=2)
            AtomicFileWriter.s_Write(stamp, expected.encode("utf-8"))
            verified = self.m_verify()
            failed = f". {verified.m_get_message()}{self.MSG_NOT_STARTED_HINT}"
            note = "" if verified.m_is_ok() else failed
            return ServiceResult.s_Ok(True, RuntimeInstallSteps.MSG_INWORLD_INSTALLED + note)
        except Exception as exc:
            message = f"{RuntimeInstallSteps.MSG_STEP_FAILED}: {exc}"
            return ServiceResult.s_Err(message, StatusCode.ERROR, False)
        finally:
            pass

    def m_save_licences(self) -> ServiceResult[bool]:
        """Keep Inworld's LICENSE and NOTICE, from the installed commit, beside the download."""
        try:
            base = (
                f"{InferenceConstants.INWORLD_LICENSE_URL_PREFIX}{InferenceConstants.INWORLD_COMMIT}"
            )
            folder = self.__m_locator.m_get_dir()
            files = [
                (f"{base}/{name}", folder / name, "")
                for name in InferenceConstants.INWORLD_LICENSE_FILES
            ]
            return RuntimeInstallSteps.s_FetchFiles(self.__m_fetcher, files)
        except Exception as exc:
            message = f"{RuntimeInstallSteps.MSG_STEP_FAILED}: {exc}"
            return ServiceResult.s_Err(message, StatusCode.ERROR, False)
        finally:
            pass

    def m_verify(self) -> ServiceResult[bool]:
        """Run the child's warm-up check and show its delay and speed."""
        try:
            command = [
                str(self.__m_locator.m_python_path()),
                InworldRuntimeLocator.s_ChildScript(),
                InworldChildMain.VERIFY_FLAG,
            ]
            code = self.__m_run(command, self.__m_locator.m_child_environment())
            if code != 0:
                return ServiceResult.s_Err(
                    InferenceConstants.MSG_INWORLD_START_FAILED, StatusCode.ERROR, False
                )
            return ServiceResult.s_Ok(True, InferenceConstants.MSG_INWORLD_READY)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass

    def m_remove(self) -> ServiceResult[bool]:
        """Delete the runtime folder, only if it is one of ours.

        The stamp goes first: a folder that is only half deleted must not count as installed.
        """
        try:
            runtime = self.__m_locator.m_get_dir()
            is_ours = (
                runtime.name == InferenceConstants.INWORLD_RUNTIME_DIR
                and (runtime / InferenceConstants.VENV_CONFIG_FILE).is_file()
            )
            if is_ours:
                (runtime / InferenceConstants.INWORLD_STAMP_FILE).unlink(missing_ok=True)
            removed = RuntimeInstallSteps.s_RemoveFolder(
                runtime, is_ours, RuntimeInstallSteps.MSG_INWORLD_REMOVED
            )
            if is_ours and removed.m_is_err():
                message = f"{removed.m_get_message()}{self.MSG_IN_USE_HINT}"
                return ServiceResult.s_Err(message, StatusCode.ERROR, False)
            return removed
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass
