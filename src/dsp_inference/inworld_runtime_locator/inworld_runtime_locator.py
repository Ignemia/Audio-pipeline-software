"""Find the separate Inworld environment and the variables its process needs."""

import json
import os
import sys
from pathlib import Path

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_inference.i_inworld_runtime_locator import IInworldRuntimeLocator
from src.dsp_inference.inference_constants import InferenceConstants
from src.dsp_inference.inworld_runtime_state import InworldRuntimeState
from src.dsp_inference.model_asset_locator import ModelAssetLocator


class InworldRuntimeLocator(IInworldRuntimeLocator):
    """Reads the installer's version stamp; never installs or downloads."""

    def __init__(self, runtime_dir: str | None = None) -> None:
        """Default to <repo>/.venv-inworld."""
        try:
            default = (
                Path(ModelAssetLocator.s_ModelDir()).parents[1]
                / InferenceConstants.INWORLD_RUNTIME_DIR
            )
            self.__m_dir: Path = Path(runtime_dir) if runtime_dir else default
        except Exception as exc:
            raise RuntimeError("Failed to initialize InworldRuntimeLocator") from exc
        finally:
            pass

    def m_get_dir(self) -> Path:
        """Return the runtime folder."""
        try:
            return self.__m_dir
        except Exception:
            return Path()
        finally:
            pass

    def m_python_path(self) -> Path:
        """Return the interpreter of the runtime."""
        try:
            if sys.platform == "win32":
                return self.__m_dir / "Scripts" / "python.exe"
            return self.__m_dir / "bin" / "python"
        except Exception:
            return Path()
        finally:
            pass

    @staticmethod
    def s_ChildScript() -> str:
        """Return the program of the Inworld process."""
        try:
            folder = Path(__file__).resolve().parents[1] / "inworld_child_main"
            return str(folder / "__init__.py")
        except Exception:
            return ""
        finally:
            pass

    @staticmethod
    def s_ExpectedStamp() -> dict[str, str]:
        """Return the versions this build of the app needs."""
        try:
            return {
                "inworld_commit": InferenceConstants.INWORLD_COMMIT,
                "torch": InferenceConstants.INWORLD_TORCH,
                "triton_windows": InferenceConstants.INWORLD_TRITON_WINDOWS,
                "weights_revision": InferenceConstants.INWORLD_WEIGHTS_REVISION,
            }
        except Exception:
            return {}
        finally:
            pass

    def m_probe(self) -> ServiceResult[InworldRuntimeState]:
        """Return installed, reason, version and the install command.

        An installation that cannot be read is reported as broken, with the command to redo it.
        """
        report = InworldRuntimeState(
            reason=InferenceConstants.MSG_INWORLD_NOT_INSTALLED,
            install_command=InferenceConstants.INWORLD_INSTALL_COMMAND,
        )
        try:
            if not self.__m_dir.is_dir() or not self.m_python_path().is_file():
                return ServiceResult.s_Ok(report, "")
            stamp_path = self.__m_dir / InferenceConstants.INWORLD_STAMP_FILE
            if not stamp_path.is_file():
                report.m_reason = InferenceConstants.MSG_INWORLD_BROKEN
                return ServiceResult.s_Ok(report, "")
            stamp = json.loads(stamp_path.read_text(encoding="utf-8"))
            expected = InworldRuntimeLocator.s_ExpectedStamp()
            if any(stamp.get(key) != value for key, value in expected.items()):
                report.m_reason = InferenceConstants.MSG_INWORLD_OUTDATED
                return ServiceResult.s_Ok(report, "")
            report.m_installed = True
            report.m_reason = ""
            report.m_version = InferenceConstants.INWORLD_COMMIT[:7]
            return ServiceResult.s_Ok(report, "")
        except Exception as exc:
            report.m_reason = InferenceConstants.MSG_INWORLD_BROKEN
            return ServiceResult.s_Err(
                f"{InferenceConstants.MSG_INWORLD_BROKEN}: {exc}", StatusCode.ERROR, report
            )
        finally:
            pass

    def m_child_environment(
        self, cuda_index: int = InferenceConstants.CUDA_INDEX_UNKNOWN
    ) -> dict[str, str]:
        """Return the environment of the Inworld process (bundled compiler, offline weights).

        cuda_index shows it one NVIDIA card only, counted in bus order; -1 leaves the choice open.
        """
        try:
            environment = dict(os.environ)
            compiler = self.__m_dir.joinpath(*InferenceConstants.INWORLD_COMPILER_PATH)
            if compiler.is_file():
                environment["CC"] = str(compiler)
            environment["TRITON_CACHE_DIR"] = str(
                self.__m_dir / InferenceConstants.INWORLD_TRITON_CACHE_DIR
            )
            environment["HF_HOME"] = str(self.__m_dir / InferenceConstants.INWORLD_HF_DIR)
            environment[InferenceConstants.HF_OFFLINE_VARIABLE] = "1"
            environment["PYTHONNOUSERSITE"] = "1"
            environment.pop("PYTHONPATH", None)
            if cuda_index >= 0:
                environment["CUDA_DEVICE_ORDER"] = "PCI_BUS_ID"
                environment["CUDA_VISIBLE_DEVICES"] = str(cuda_index)
            return environment
        except Exception:
            return dict(os.environ)
        finally:
            pass
