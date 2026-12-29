"""Find the separate Inworld environment and the variables its process needs."""

import json
import os
import sys
from pathlib import Path

from src.common import FileDigest, FileDigestCache, RepositoryRoot
from src.dsp_core import ServiceResult, StatusCode
from src.dsp_inference.i_inworld_runtime_locator import IInworldRuntimeLocator
from src.dsp_inference.inference_constants import InferenceConstants
from src.dsp_inference.inworld_runtime_state import InworldRuntimeState


class InworldRuntimeLocator(IInworldRuntimeLocator):
    """Reads the installer's version stamp and checks the weights; never installs or downloads."""

    def __init__(self, runtime_dir: str | None = None) -> None:
        """Default to <repo>/.venv-inworld."""
        try:
            default = RepositoryRoot.s_Find() / InferenceConstants.INWORLD_RUNTIME_DIR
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

    def m_weights_path(self) -> Path:
        """Return the weights of the pinned revision; older ones may lie beside them."""
        try:
            folder = InferenceConstants.HF_MODEL_FOLDER.format(
                repo=InferenceConstants.INWORLD_REPO_ID.replace("/", "--"),
                revision=InferenceConstants.INWORLD_WEIGHTS_REVISION,
            )
            downloads = self.__m_dir / InferenceConstants.INWORLD_HF_DIR
            return downloads / folder / InferenceConstants.INWORLD_WEIGHTS_FILE
        except Exception:
            return Path()
        finally:
            pass

    def m_check_weights(self) -> ServiceResult[bool]:
        """Return Ok when the pinned weights are there and unchanged.

        A file that cannot be read now (held by a virus scanner) gives the error of the read:
        nothing has to be installed again.
        """
        try:
            weights = self.m_weights_path()
            if not weights.is_file():
                return ServiceResult.s_Err(
                    InferenceConstants.MSG_INWORLD_BROKEN, StatusCode.ERROR, False
                )
            fingerprint = FileDigestCache.s_OfFile(str(weights))
            if fingerprint.m_is_err():
                return fingerprint.m_as_error(False)
            if fingerprint.m_get_data() != InferenceConstants.INWORLD_WEIGHTS_SHA256:
                return ServiceResult.s_Err(
                    InferenceConstants.MSG_INWORLD_BROKEN, StatusCode.ERROR, False
                )
            return ServiceResult.s_Ok(True, "")
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass

    @staticmethod
    def s_PackageDigest() -> str:
        """Return the checksum of the versions the lock file pins; "" when it cannot be read."""
        try:
            lock = RepositoryRoot.s_Find() / InferenceConstants.INWORLD_LOCK_FILE
            lines = lock.read_text(encoding="utf-8").splitlines()
            # A package line starts with its name; comments and checksum lines do not count.
            pins = [line.split(";")[0].rstrip(" \\") for line in lines if line[:1].isalnum()]
            return FileDigest.s_OfBytes("\n".join(pins).encode("utf-8"))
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
                "packages": InworldRuntimeLocator.s_PackageDigest(),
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
        try:
            report = InworldRuntimeState(
                reason=InferenceConstants.MSG_INWORLD_NOT_INSTALLED,
                install_command=InferenceConstants.INWORLD_INSTALL_COMMAND,
            )
            if not self.__m_dir.is_dir() or not self.m_python_path().is_file():
                return ServiceResult.s_Ok(report, "")
            stamp_path = self.__m_dir / InferenceConstants.INWORLD_STAMP_FILE
            if not stamp_path.is_file():
                report.m_reason = InferenceConstants.MSG_INWORLD_BROKEN
                return ServiceResult.s_Ok(report, "")
            unrecorded = {"packages": InferenceConstants.INWORLD_UNRECORDED_PACKAGES}
            stamp = {**unrecorded, **json.loads(stamp_path.read_text(encoding="utf-8"))}
            expected = InworldRuntimeLocator.s_ExpectedStamp()
            if any(stamp.get(key) != value for key, value in expected.items()):
                report.m_reason = InferenceConstants.MSG_INWORLD_OUTDATED
                return ServiceResult.s_Ok(report, "")
            weights = self.m_check_weights()
            if weights.m_is_err():
                report.m_reason = weights.m_get_message()
                return ServiceResult.s_Ok(report, "")
            report.m_installed = True
            report.m_reason = ""
            short = InferenceConstants.SHORT_COMMIT_CHARS
            report.m_version = InferenceConstants.INWORLD_COMMIT[:short]
            return ServiceResult.s_Ok(report, "")
        except Exception as exc:
            broken = InworldRuntimeState(
                reason=InferenceConstants.MSG_INWORLD_BROKEN,
                install_command=InferenceConstants.INWORLD_INSTALL_COMMAND,
            )
            return ServiceResult.s_Err(
                f"{InferenceConstants.MSG_INWORLD_BROKEN}: {exc}", StatusCode.ERROR, broken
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
            for name in InferenceConstants.HF_CACHE_VARIABLES:
                environment.pop(name, None)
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
