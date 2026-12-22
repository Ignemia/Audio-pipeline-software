"""Build .venv-inworld with pinned packages and weights (user command only, several GB)."""

import json
import platform
import shutil
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_inference import InferenceConstants as C
from src.dsp_inference import InworldRuntimeLocator, ModelAssetLocator
from tools.inworld_runtime.mlx_runtime_installer import MlxRuntimeInstaller


class InworldRuntimeInstaller:
    """Every package and file is pinned; the folder can be removed at any time."""

    ACTIONS: tuple[str, ...] = ("install", "verify", "remove")
    MSG_USAGE: str = "usage: inworld_runtime install | verify | remove"
    MSG_PLATFORM: str = "Inworld needs Windows with an NVIDIA card, or a Mac with an Apple chip"
    MSG_NO_GPU: str = "No NVIDIA graphics card found (nvidia-smi is missing)"
    MSG_NO_SPACE: str = "Not enough free disk space (10 GB needed)"
    MSG_STEP_FAILED: str = "Installation step failed"
    MSG_WEIGHTS: str = "Downloaded weights do not match the pinned SHA-256"
    MSG_INSTALLED: str = "Inworld installed"
    MSG_REMOVED: str = "Inworld removed"
    MSG_CHECK_LATER: str = (
        ". The speed check did not pass right now (see the line above); the app uses DPDFNet "
        "until it does."
    )

    def __init__(
        self,
        locator: InworldRuntimeLocator | None = None,
        run_command: Callable[[list[str], dict[str, str]], int] | None = None,
    ) -> None:
        """run_command is replaced in tests."""
        try:
            self.__m_locator: InworldRuntimeLocator = locator or InworldRuntimeLocator()
            self.__m_run: Callable[[list[str], dict[str, str]], int] = (
                run_command or InworldRuntimeInstaller.s_Run
            )
        except Exception as exc:
            raise RuntimeError("Failed to initialize InworldRuntimeInstaller") from exc
        finally:
            pass

    @staticmethod
    def s_Run(command: list[str], environment: dict[str, str]) -> int:
        """Run a command with its output shown to the user."""
        try:
            return subprocess.call(command, env=environment)
        except Exception as exc:
            print(f"{command[0]}: {exc}", file=sys.stderr)
            return 1
        finally:
            pass

    def __m_precheck(self) -> ServiceResult[bool]:
        """Fail early on the wrong platform, no NVIDIA card or a full disk."""
        try:
            if sys.platform != "win32":
                return ServiceResult.s_Err(self.MSG_PLATFORM, StatusCode.ERROR, False)
            if shutil.which("nvidia-smi") is None:
                return ServiceResult.s_Err(self.MSG_NO_GPU, StatusCode.ERROR, False)
            free = shutil.disk_usage(self.__m_locator.m_get_dir().parent).free
            if free < C.INWORLD_REQUIRED_FREE_BYTES and not self.__m_locator.m_get_dir().is_dir():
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
            pip = [python, "-m", "pip", "install", "--disable-pip-version-check"]
            torch = [f"torch=={C.INWORLD_TORCH}", f"torchaudio=={C.INWORLD_TORCH}"]
            fetch = (
                "from huggingface_hub import hf_hub_download as get; "
                f"print(get('{C.INWORLD_REPO_ID}', '{C.INWORLD_WEIGHTS_FILE}', "
                f"revision='{C.INWORLD_WEIGHTS_REVISION}'))"
            )
            return [
                [sys.executable, "-m", "venv", str(runtime)],
                [*pip, "--upgrade", "pip"],
                [*pip, *torch, "--index-url", C.INWORLD_TORCH_INDEX],
                [*pip, "numpy", "safetensors", "soundfile", "huggingface_hub", "setuptools"],
                [*pip, f"triton-windows=={C.INWORLD_TRITON_WINDOWS}"],
                [*pip, "--no-deps", C.INWORLD_PACKAGE_URL],
                [python, "-c", fetch],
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
            stamp = runtime / C.INWORLD_STAMP_FILE
            stamp.unlink(missing_ok=True)
            online = self.__m_locator.m_child_environment()
            online.pop("HF_HUB_OFFLINE", None)
            for command in self.m_get_steps():
                if self.__m_run(command, online) != 0:
                    return ServiceResult.s_Err(
                        f"{self.MSG_STEP_FAILED}: {' '.join(command[:5])}", StatusCode.ERROR, False
                    )
            weights = list((runtime / "hf").rglob(C.INWORLD_WEIGHTS_FILE))
            if (
                not weights
                or ModelAssetLocator.s_Sha256(str(weights[0])) != C.INWORLD_WEIGHTS_SHA256
            ):
                return ServiceResult.s_Err(self.MSG_WEIGHTS, StatusCode.ERROR, False)
            stamp.write_text(
                json.dumps(InworldRuntimeLocator.s_ExpectedStamp(), indent=2), encoding="utf-8"
            )
            verified = self.m_verify()
            note = "" if verified.m_is_ok() else self.MSG_CHECK_LATER
            return ServiceResult.s_Ok(True, self.MSG_INSTALLED + note)
        except Exception as exc:
            return ServiceResult.s_Err(f"{self.MSG_STEP_FAILED}: {exc}", StatusCode.ERROR, False)
        finally:
            pass

    def m_verify(self) -> ServiceResult[bool]:
        """Run the child's warm-up check and show its delay and speed."""
        try:
            script = Path(__file__).resolve().parents[3] / "src" / "dsp_inference"
            command = [
                str(self.__m_locator.m_python_path()),
                str(script / "inworld_child_main" / "__init__.py"),
                "--verify",
            ]
            code = self.__m_run(command, self.__m_locator.m_child_environment())
            if code != 0:
                return ServiceResult.s_Err(C.MSG_INWORLD_START_FAILED, StatusCode.ERROR, False)
            return ServiceResult.s_Ok(True, C.MSG_INWORLD_READY)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass

    def m_remove(self) -> ServiceResult[bool]:
        """Delete the runtime folder, only if it is one of ours."""
        try:
            runtime = self.__m_locator.m_get_dir()
            if not runtime.is_dir():
                return ServiceResult.s_Ok(True, self.MSG_REMOVED)
            if runtime.name != C.INWORLD_RUNTIME_DIR or not (runtime / "pyvenv.cfg").is_file():
                return ServiceResult.s_Err(f"Not removing {runtime}", StatusCode.ERROR, False)
            shutil.rmtree(runtime)
            return ServiceResult.s_Ok(True, self.MSG_REMOVED)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass

    @staticmethod
    def s_Main(argv: list[str]) -> int:
        """CLI entry point."""
        try:
            apple = sys.platform == "darwin" and platform.machine() == "arm64"
            installer = MlxRuntimeInstaller() if apple else InworldRuntimeInstaller()
            if len(argv) != 1 or argv[0] not in InworldRuntimeInstaller.ACTIONS:
                print(InworldRuntimeInstaller.MSG_USAGE, file=sys.stderr)
                return 1
            action = {
                "install": installer.m_install,
                "verify": installer.m_verify,
                "remove": installer.m_remove,
            }[argv[0]]
            result = action()
            print(result.m_get_message())
            return 0 if result.m_is_ok() else 1
        except Exception as exc:
            print(f"Inworld runtime command failed: {exc}", file=sys.stderr)
            return 1
        finally:
            pass
