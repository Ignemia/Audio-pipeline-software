"""Explicit, hash-verified download of the Silero VAD model (weights are never bundled)."""

import sys
from collections.abc import Callable
from pathlib import Path

from src.common import VerifiedFileFetcher
from src.dsp_core import ServiceResult, StatusCode
from src.dsp_inference import (
    InferenceConstants,
    ModelAssetCatalog,
    ModelAssetId,
    ModelAssetLocator,
    ModelAssetSpec,
)
from tools.model_fetcher.pinned_model_fetcher import PinnedModelFetcher


class SileroModelFetcher:
    """The pinned Silero files on top of the general VerifiedFileFetcher."""

    SPEC: ModelAssetSpec = next(
        spec for spec in ModelAssetCatalog.s_All() if spec.m_model_id == ModelAssetId.SILERO
    )
    LICENSE_URL: str = SPEC.m_license_url
    MSG_OK: str = "Silero VAD model fetched and verified"

    def __init__(
        self,
        url: str = SPEC.m_url,
        expected_sha256: str = SPEC.m_sha256,
        opener: Callable[[str], bytes] | None = None,
        file_name: str = SPEC.m_file_name,
    ) -> None:
        """Store the pin; opener defaults to a urllib GET (injected in tests)."""
        try:
            self.__m_url: str = url
            self.__m_expected: str = expected_sha256
            self.__m_fetcher: VerifiedFileFetcher = VerifiedFileFetcher(opener)
            self.__m_file_name: str = file_name
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize SileroModelFetcher: {exc}") from exc
        finally:
            pass

    def m_fetch(self, dest_dir: str | Path) -> ServiceResult[str]:
        """Download, verify and atomically write; nothing is written on any error."""
        try:
            target = Path(dest_dir) / self.__m_file_name
            fetched = self.__m_fetcher.m_fetch(self.__m_url, self.__m_expected, target)
            if fetched.m_is_err():
                return fetched
            return ServiceResult.s_Ok(str(target), self.MSG_OK)
        except Exception as exc:
            return ServiceResult.s_Err(
                f"{InferenceConstants.MSG_MODEL_FETCH_FAILED}: {exc}", StatusCode.ERROR, ""
            )
        finally:
            pass

    @staticmethod
    def s_FetchModelAndLicense(
        dest_dir: str | Path, opener: Callable[[str], bytes] | None = None
    ) -> ServiceResult[str]:
        """Fetch the MIT LICENSE first, then the pinned model; returns the model path."""
        try:
            found = ModelAssetCatalog.s_Get(ModelAssetId.SILERO)
            spec = found.m_get_data()
            if spec is None:
                return ServiceResult.s_Err(found.m_get_message(), StatusCode.ERROR, "")
            fetched = PinnedModelFetcher(opener).m_fetch_license_first(spec, dest_dir)
            if fetched.m_is_err():
                return fetched
            return ServiceResult.s_Ok(str(fetched.m_get_data()), SileroModelFetcher.MSG_OK)
        except Exception as exc:
            return ServiceResult.s_Err(
                f"{InferenceConstants.MSG_MODEL_FETCH_FAILED}: {exc}", StatusCode.ERROR, ""
            )
        finally:
            pass

    @staticmethod
    def s_Main() -> int:
        """CLI: fetch silero_vad.onnx + its MIT LICENSE into the git-ignored assets/models."""
        try:
            dest = Path(ModelAssetLocator.s_ModelDir())
            result = SileroModelFetcher.s_FetchModelAndLicense(dest)
            print(result.m_get_message(), result.m_get_data())
            return 0 if result.m_is_ok() else 1
        except Exception as exc:
            print(f"{InferenceConstants.MSG_MODEL_FETCH_FAILED}: {exc}", file=sys.stderr)
            return 1
        finally:
            pass
