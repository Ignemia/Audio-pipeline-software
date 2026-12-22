"""Explicit, hash-verified download of any catalog model and its licence text."""

import sys
from collections.abc import Callable
from pathlib import Path

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_inference import ModelAssetCatalog, ModelAssetLocator, ModelAssetSpec
from tools.model_fetcher.silero_model_fetcher import SileroModelFetcher


class PinnedModelFetcher:
    """Downloads one spec atomically into a directory, then saves its licence beside it."""

    LICENSE_PREFIX: str = "LICENSE-"
    MSG_LICENSE_MISSING: str = "Model fetched, but its licence text could not be saved"

    def __init__(self, opener: Callable[[str], bytes] | None = None) -> None:
        """Opener defaults to a urllib GET (injected in tests)."""
        try:
            self.__m_opener: Callable[[str], bytes] = opener or SileroModelFetcher.s_UrlOpen
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize PinnedModelFetcher: {exc}") from exc
        finally:
            pass

    def m_fetch(self, spec: ModelAssetSpec, dest_dir: str | Path) -> ServiceResult[str]:
        """Download, verify and write the model; nothing is written on a hash mismatch."""
        try:
            fetcher = SileroModelFetcher(
                spec.m_url, spec.m_sha256, self.__m_opener, spec.m_file_name
            )
            result = fetcher.m_fetch(dest_dir)
            if result.m_is_err():
                return result
            try:
                text = self.__m_opener(spec.m_license_url)
                name = f"{self.LICENSE_PREFIX}{spec.m_model_id}"
                (Path(dest_dir) / name).write_bytes(text)
            except Exception as exc:
                return ServiceResult.s_Ok(
                    result.m_get_data() or "", f"{self.MSG_LICENSE_MISSING}: {exc}"
                )
            return result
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
