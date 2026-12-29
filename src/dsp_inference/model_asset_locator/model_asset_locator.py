"""Resolve and verify user-downloaded model files (never downloads)."""

import os
from pathlib import Path

from src.common import FileDigestCache, RepositoryRoot
from src.dsp_core import ServiceResult, StatusCode
from src.dsp_inference.inference_constants import InferenceConstants
from src.dsp_inference.model_asset_spec import ModelAssetSpec


class ModelAssetLocator:
    """Path override or the git-ignored assets/models default, checked against the pin."""

    @staticmethod
    def s_ModelDir() -> str:
        """Return <repo>/assets/models (repo = the folder with pyproject.toml)."""
        try:
            return str(RepositoryRoot.s_Find() / InferenceConstants.MODEL_DIR_REL)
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

    @staticmethod
    def s_InModelDir(model_path: str) -> str:
        """Return the full path of a file that lies in assets/models, "" for any other path.

        A path from a settings file goes through here before anything opens it. Only the text is
        compared: one look at a network path already makes Windows sign in to that computer.
        """
        try:
            folder = os.path.normpath(ModelAssetLocator.s_ModelDir())
            wanted = os.path.normpath(os.path.join(folder, model_path.strip()))
            is_inside = os.path.normcase(wanted).startswith(os.path.normcase(folder) + os.sep)
            return wanted if is_inside else ""
        except Exception:
            return ""
        finally:
            pass

    def m_get_sha256(self, path: str) -> ServiceResult[str]:
        """Return the fingerprint from the shared cache, so that status polling stays cheap."""
        try:
            return FileDigestCache.s_OfFile(path)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, "")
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
            fingerprint = self.m_get_sha256(path)
            if fingerprint.m_is_err():
                return fingerprint
            if fingerprint.m_get_data() != spec.m_sha256:
                return ServiceResult.s_Err(
                    f"{InferenceConstants.MSG_MODEL_HASH}: {path}", StatusCode.ERROR, ""
                )
            return ServiceResult.s_Ok(str(Path(path).resolve()), InferenceConstants.MSG_MODEL_OK)
        except Exception as exc:
            return ServiceResult.s_Err(
                f"{InferenceConstants.MSG_MODEL_RESOLVE_FAILED}: {exc}", StatusCode.ERROR, ""
            )
        finally:
            pass
