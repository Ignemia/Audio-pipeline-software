"""The pip command, the file downloads and the removal the runtime installers share."""

import shutil
from pathlib import Path

from src.common import VerifiedFileFetcher
from src.dsp_core import ServiceResult, StatusCode
from src.dsp_inference import InferenceConstants


class RuntimeInstallSteps:
    """One spelling of each step and of its messages."""

    MSG_STEP_FAILED: str = "Installation step failed"
    MSG_INWORLD_INSTALLED: str = "Inworld installed"
    MSG_INWORLD_REMOVED: str = "Inworld removed"

    @staticmethod
    def s_Pip(python: str, *arguments: str) -> list[str]:
        """Return a pip command of the given interpreter."""
        try:
            return [python, "-m", "pip", *arguments]
        except Exception:
            return []
        finally:
            pass

    @staticmethod
    def s_FetchFiles(
        fetcher: VerifiedFileFetcher, files: list[tuple[str, Path, str]]
    ) -> ServiceResult[bool]:
        """Download each (url, target, digest); an empty digest is a licence text without a pin."""
        try:
            for url, target, digest in files:
                if digest:
                    fetched = fetcher.m_fetch(url, digest, target)
                else:  # nothing runs a licence text
                    fetched = fetcher.m_fetch_unpinned(url, target)
                if fetched.m_is_err():
                    message = f"{RuntimeInstallSteps.MSG_STEP_FAILED}: {fetched.m_get_message()}"
                    return ServiceResult.s_Err(message, StatusCode.ERROR, False)
            return ServiceResult.s_Ok(True, "")
        except Exception as exc:
            message = f"{RuntimeInstallSteps.MSG_STEP_FAILED}: {exc}"
            return ServiceResult.s_Err(message, StatusCode.ERROR, False)
        finally:
            pass

    @staticmethod
    def s_RemoveFolder(folder: Path, is_ours: bool) -> ServiceResult[bool]:
        """Delete a folder of Inworld, only if it is one of ours; a missing one is already done."""
        try:
            if folder.is_dir():
                if not is_ours:
                    message = f"{InferenceConstants.MSG_NOT_REMOVING} {folder}"
                    return ServiceResult.s_Err(message, StatusCode.ERROR, False)
                shutil.rmtree(folder)
            return ServiceResult.s_Ok(True, RuntimeInstallSteps.MSG_INWORLD_REMOVED)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass
