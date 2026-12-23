"""Resolve and verify user-downloaded model files (never downloads)."""

from pathlib import Path

from src.common import FileDigest
from src.dsp_core import ServiceResult, StatusCode
from src.dsp_inference.inference_constants import InferenceConstants
from src.dsp_inference.model_asset_spec import ModelAssetSpec


class ModelAssetLocator:
    """Path override or the git-ignored assets/models default, checked against the pin."""

    def __init__(self) -> None:
        """Start with an empty hash cache (path, size and mtime keyed)."""
        try:
            self.__m_hashes: dict[tuple[str, int, int], str] = {}
        except Exception as exc:
            raise RuntimeError("Failed to initialize ModelAssetLocator") from exc
        finally:
            pass

    @staticmethod
    def s_ModelDir() -> str:
        """Return <repo>/assets/models (repo = the folder with pyproject.toml)."""
        try:
            here = Path(__file__).resolve()
            root = next(
                (
                    folder
                    for folder in here.parents
                    if (folder / InferenceConstants.REPO_MARKER_FILE).is_file()
                ),
                Path.cwd(),
            )
            return str(root / InferenceConstants.MODEL_DIR_REL)
        except Exception:
            return str(Path(InferenceConstants.MODEL_DIR_REL))
        finally:
            pass

    @staticmethod
    def s_PathFor(spec: ModelAssetSpec) -> str:
        """Return the default path of a model."""
        try:
            return str(Path(ModelAssetLocator.s_ModelDir()) / spec.m_file_name)
        except Exception:
            return ""
        finally:
            pass

    def m_get_sha256(self, path: str) -> str:
        """Hash once per (path, size, mtime) so status polling stays cheap."""
        try:
            info = Path(path).stat()
            key = (path, info.st_size, info.st_mtime_ns)
            digest = self.__m_hashes.get(key, "")
            if not digest:
                digest = FileDigest.s_OfFile(path)
                self.__m_hashes[key] = digest
            return digest
        except Exception:
            return ""
        finally:
            pass

    def m_resolve(self, spec: ModelAssetSpec, override: str = "") -> ServiceResult[str]:
        """Return the verified absolute model path, or an error (missing or hash mismatch)."""
        try:
            path = override.strip() if override else ""
            if not path:
                path = ModelAssetLocator.s_PathFor(spec)
            if not Path(path).is_file():
                return ServiceResult.s_Err(
                    f"{InferenceConstants.MSG_MODEL_MISSING}: {path}", StatusCode.ERROR, ""
                )
            if self.m_get_sha256(path) != spec.m_sha256:
                return ServiceResult.s_Err(
                    f"{InferenceConstants.MSG_MODEL_HASH}: {path}", StatusCode.ERROR, ""
                )
            return ServiceResult.s_Ok(str(Path(path).resolve()), InferenceConstants.MSG_MODEL_OK)
        except Exception as exc:
            return ServiceResult.s_Err(f"Model resolve failed: {exc}", StatusCode.ERROR, "")
        finally:
            pass
