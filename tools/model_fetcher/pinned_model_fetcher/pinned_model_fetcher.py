"""Explicit, hash-verified download of any catalog model and its licence text."""

import sys
from collections.abc import Callable
from pathlib import Path

from src.common import VerifiedFileFetcher
from src.dsp_core import ServiceResult, StatusCode
from src.dsp_inference import ModelAssetCatalog, ModelAssetLocator, ModelAssetSpec


class PinnedModelFetcher:
    """Downloads one spec atomically into a directory, then saves its licence beside it."""

    LICENSE_PREFIX: str = "LICENSE-"
    MSG_OK: str = "Model fetched and verified"
    MSG_LICENSE_MISSING: str = "Model fetched, but its licence text could not be saved"

    def __init__(self, opener: Callable[[str], bytes] | None = None) -> None:
        """Opener defaults to a urllib GET (injected in tests)."""
        try:
            self.__m_fetcher: VerifiedFileFetcher = VerifiedFileFetcher(opener)
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize PinnedModelFetcher: {exc}") from exc
        finally:
            pass

    def m_fetch(self, spec: ModelAssetSpec, dest_dir: str | Path) -> ServiceResult[str]:
        """Download, verify and write the model; nothing is written on a hash mismatch."""
        try:
            model = Path(dest_dir) / spec.m_file_name
            fetched = self.__m_fetcher.m_fetch(spec.m_url, spec.m_sha256, model)
            if fetched.m_is_err():
                return fetched
            text = Path(dest_dir) / f"{self.LICENSE_PREFIX}{spec.m_model_id}"
            licence = self.__m_fetcher.m_fetch(spec.m_license_url, "", text)
            if licence.m_is_err():
                note = f"{self.MSG_LICENSE_MISSING}: {licence.m_get_message()}"
                return ServiceResult.s_Ok(str(model), note)
            return ServiceResult.s_Ok(str(model), self.MSG_OK)
        except Exception as exc:
            return ServiceResult.s_Err(f"Model fetch failed: {exc}", StatusCode.ERROR, "")
        finally:
            pass

    @staticmethod
    def s_Main(model_ids: list[str]) -> int:
        """CLI: fetch the named catalog models into assets/models."""
        try:
            for model_id in model_ids:
                found = ModelAssetCatalog.s_Get(model_id)
                spec = found.m_get_data()
                if spec is None:
                    print(found.m_get_message(), file=sys.stderr)
                    return 1
                result = PinnedModelFetcher().m_fetch(spec, ModelAssetLocator.s_ModelDir())
                print(result.m_get_message(), result.m_get_data())
                if result.m_is_err():
                    return 1
            return 0
        except Exception as exc:
            print(f"Model fetch failed: {exc}", file=sys.stderr)
            return 1
        finally:
            pass
