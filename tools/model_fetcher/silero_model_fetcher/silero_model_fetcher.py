"""Explicit, hash-verified download of the Silero VAD model (never bundled, plan Q2)."""

import sys
from collections.abc import Callable
from pathlib import Path

from src.common import VerifiedFileFetcher
from src.dsp_core import ServiceResult, StatusCode
from src.dsp_inference import ModelAssetLocator
from src.dsp_nodes.speech_gate import SpeechGateConstants


class SileroModelFetcher:
    """The pinned Silero files on top of the general VerifiedFileFetcher."""

    LICENSE_URL: str = (
        "https://raw.githubusercontent.com/snakers4/silero-vad/"
        f"{SpeechGateConstants.SILERO_UPSTREAM_COMMIT}/LICENSE"
    )
    LICENSE_FILE_NAME: str = "LICENSE-silero-vad"
    MSG_OK: str = "Silero VAD model fetched and verified"

    def __init__(
        self,
        url: str = SpeechGateConstants.SILERO_UPSTREAM_URL,
        expected_sha256: str = SpeechGateConstants.SILERO_SHA256,
        opener: Callable[[str], bytes] | None = None,
        file_name: str = SpeechGateConstants.SILERO_FILE_NAME,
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
            return ServiceResult.s_Err(f"Model fetch failed: {exc}", StatusCode.ERROR, "")
        finally:
            pass

    @staticmethod
    def s_FetchModelAndLicense(
        dest_dir: str | Path, opener: Callable[[str], bytes] | None = None
    ) -> ServiceResult[str]:
        """Fetch the MIT LICENSE first, then the pinned model; returns the model path.

        Licence first: the model is never installed without it, and a licence failure leaves the
        download retryable instead of reporting an installed model as failed.
        """
        try:
            licence = SileroModelFetcher(
                SileroModelFetcher.LICENSE_URL,
                "",
                opener,
                SileroModelFetcher.LICENSE_FILE_NAME,
            ).m_fetch(dest_dir)
            if licence.m_is_err():
                return ServiceResult.s_Err(licence.m_get_message(), StatusCode.ERROR, "")
            return SileroModelFetcher(opener=opener).m_fetch(dest_dir)
        except Exception as exc:
            return ServiceResult.s_Err(f"Model fetch failed: {exc}", StatusCode.ERROR, "")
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
            print(f"Model fetch failed: {exc}", file=sys.stderr)
            return 1
        finally:
            pass
