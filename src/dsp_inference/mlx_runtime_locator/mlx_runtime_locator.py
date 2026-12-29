"""Find the files that run Inworld on a Mac with an Apple chip, without PyTorch."""

import importlib.util
from pathlib import Path

from src.common import FileDigestCache
from src.dsp_core import ServiceResult, StatusCode
from src.dsp_inference.i_inworld_runtime_locator import IInworldRuntimeLocator
from src.dsp_inference.inference_constants import InferenceConstants
from src.dsp_inference.inworld_runtime_state import InworldRuntimeState
from src.dsp_inference.model_asset_locator import ModelAssetLocator


class MlxRuntimeLocator(IInworldRuntimeLocator):
    """Checks every file against its pin before use; one of them is program code."""

    def __init__(self, folder: str | None = None, has_mlx: bool | None = None) -> None:
        """Default to <repo>/assets/models/inworld-mlx; has_mlx replaces the package check."""
        try:
            default = Path(ModelAssetLocator.s_ModelDir()) / InferenceConstants.MLX_DIR
            self.__m_dir: Path = Path(folder) if folder else default
            self.__m_has_mlx: bool | None = has_mlx
        except Exception as exc:
            raise RuntimeError("Failed to initialize MlxRuntimeLocator") from exc
        finally:
            pass

    def m_get_dir(self) -> Path:
        """Return the folder of the files."""
        try:
            return self.__m_dir
        except Exception:
            return Path()
        finally:
            pass

    def m_check_files(self) -> ServiceResult[bool]:
        """Return Ok when every file is there and unchanged."""
        try:
            for name, digest in InferenceConstants.MLX_FILES:
                path = self.__m_dir / name
                if not path.is_file():
                    return ServiceResult.s_Err(
                        InferenceConstants.MSG_INWORLD_NOT_INSTALLED, StatusCode.ERROR, False
                    )
                fingerprint = FileDigestCache.s_OfFile(str(path))
                if fingerprint.m_is_err():
                    return fingerprint.m_as_error(False)
                if fingerprint.m_get_data() != digest.upper():
                    return ServiceResult.s_Err(
                        InferenceConstants.MSG_INWORLD_BROKEN, StatusCode.ERROR, False
                    )
            return ServiceResult.s_Ok(True, "")
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass

    def m_probe(self) -> ServiceResult[InworldRuntimeState]:
        """Return installed, reason, version and the install command, as on Windows.

        An installation that cannot be read is reported as broken, with the command to redo it.
        """
        try:
            report = InworldRuntimeState(
                reason=InferenceConstants.MSG_INWORLD_NOT_INSTALLED,
                install_command=InferenceConstants.MLX_INSTALL_COMMAND,
            )
            has_mlx = self.__m_has_mlx
            if has_mlx is None:
                has_mlx = importlib.util.find_spec("mlx") is not None
            checked = self.m_check_files()
            if checked.m_is_err():
                report.m_reason = checked.m_get_message()
            elif has_mlx:
                report.m_installed = True
                report.m_reason = ""
                short = InferenceConstants.SHORT_COMMIT_CHARS
                report.m_version = InferenceConstants.MLX_REVISION[:short]
            return ServiceResult.s_Ok(report, "")
        except Exception as exc:
            broken = InworldRuntimeState(
                reason=InferenceConstants.MSG_INWORLD_BROKEN,
                install_command=InferenceConstants.MLX_INSTALL_COMMAND,
            )
            return ServiceResult.s_Err(
                f"{InferenceConstants.MSG_INWORLD_BROKEN}: {exc}", StatusCode.ERROR, broken
            )
        finally:
            pass
