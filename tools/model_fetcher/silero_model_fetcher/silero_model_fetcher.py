"""Explicit, hash-verified download of the Silero VAD model (never bundled, plan Q2)."""

import hashlib
import os
import sys
import tempfile
from collections.abc import Callable
from pathlib import Path

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_inference import ModelAssetLocator
from src.dsp_nodes.speech_gate import SpeechGateConstants


class SileroModelFetcher:
    """Downloads one pinned file, verifies SHA-256 and writes it atomically into dest_dir."""

    TIMEOUT_S: float = 30.0
    LICENSE_URL: str = (
        "https://raw.githubusercontent.com/snakers4/silero-vad/"
        f"{SpeechGateConstants.SILERO_UPSTREAM_COMMIT}/LICENSE"
    )
    LICENSE_FILE_NAME: str = "LICENSE-silero-vad"
    MSG_HASH: str = "Downloaded file SHA-256 does not match the pin"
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
            self.__m_expected: str = expected_sha256.upper()
            self.__m_opener: Callable[[str], bytes] = opener or SileroModelFetcher.s_UrlOpen
            self.__m_file_name: str = file_name
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize SileroModelFetcher: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_UrlOpen(url: str) -> bytes:
        """HTTP GET with a timeout (urllib imported lazily: no network at import)."""
        try:
            import urllib.request

            with urllib.request.urlopen(url, timeout=SileroModelFetcher.TIMEOUT_S) as resp:
                return bytes(resp.read())
        except Exception as exc:
            raise OSError(f"Download failed for {url}: {exc}") from exc
        finally:
            pass

    def m_fetch(self, dest_dir: str | Path) -> ServiceResult[str]:
        """Download, verify and atomically write; nothing is written on any error."""
        try:
            payload = self.__m_opener(self.__m_url)
            digest = hashlib.sha256(payload).hexdigest().upper()
            if self.__m_expected and digest != self.__m_expected:
                return ServiceResult.s_Err(f"{self.MSG_HASH}: {digest}", StatusCode.ERROR, "")
            dest = Path(dest_dir)
            dest.mkdir(parents=True, exist_ok=True)
            target = dest / self.__m_file_name
            fd, tmp = tempfile.mkstemp(prefix=".fetch-", dir=str(dest))
            try:
                with os.fdopen(fd, "wb") as fh:
                    fh.write(payload)
                os.replace(tmp, target)
            except Exception:
                Path(tmp).unlink(missing_ok=True)
                raise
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
