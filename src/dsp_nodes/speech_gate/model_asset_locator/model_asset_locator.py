"""Resolve and verify the user-fetched Silero model (never downloads, Q2)."""

import hashlib
from pathlib import Path

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_nodes.speech_gate.speech_gate_constants import SpeechGateConstants as C


class ModelAssetLocator:
    """Path override or the git-ignored assets/models default, checked against the pin."""

    def __init__(self, expected_sha256: str = C.SILERO_SHA256) -> None:
        """Store the pinned hash."""
        try:
            self.__m_expected: str = expected_sha256.upper()
        except Exception as exc:
            raise RuntimeError("Failed to initialize ModelAssetLocator") from exc
        finally:
            pass

    @staticmethod
    def s_DefaultModelPath() -> str:
        """Return <repo>/assets/models/silero_vad.onnx (repo = folder with pyproject.toml)."""
        try:
            here = Path(__file__).resolve()
            root = next((p for p in here.parents if (p / C.REPO_MARKER_FILE).is_file()), Path.cwd())
            return str(root / C.MODEL_DIR_REL / C.SILERO_FILE_NAME)
        except Exception:
            return str(Path(C.MODEL_DIR_REL) / C.SILERO_FILE_NAME)
        finally:
            pass

    @staticmethod
    def s_Sha256(path: str) -> str:
        """Return the upper-case SHA-256 hex digest of a file."""
        try:
            digest = hashlib.sha256()
            with open(path, "rb") as fh:
                for chunk in iter(lambda: fh.read(C.HASH_CHUNK_BYTES), b""):
                    digest.update(chunk)
            return digest.hexdigest().upper()
        except Exception:
            return ""
        finally:
            pass

    def m_resolve(self, model_path: str) -> ServiceResult[str]:
        """Return the verified absolute model path, or an error (missing / hash mismatch)."""
        try:
            path = model_path.strip() if model_path else ""
            if not path:
                path = ModelAssetLocator.s_DefaultModelPath()
            if not Path(path).is_file():
                return ServiceResult.s_Err(f"{C.MSG_MODEL_MISSING}: {path}", StatusCode.ERROR, "")
            if ModelAssetLocator.s_Sha256(path) != self.__m_expected:
                return ServiceResult.s_Err(f"{C.MSG_MODEL_HASH}: {path}", StatusCode.ERROR, "")
            return ServiceResult.s_Ok(str(Path(path).resolve()), C.MSG_MODEL_OK)
        except Exception as exc:
            return ServiceResult.s_Err(f"Model resolve failed: {exc}", StatusCode.ERROR, "")
        finally:
            pass
