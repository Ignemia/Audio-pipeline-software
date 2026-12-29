"""Fetch Inworld for a Mac with an Apple chip: MLX, files and licences (user command only)."""

import shutil
import sys
from collections.abc import Callable

from src.common import VerifiedFileFetcher, VisibleCommandRunner
from src.dsp_core import ServiceResult, StatusCode
from src.dsp_inference import InferenceConstants, MlxRuntimeLocator
from tools.inworld_runtime.i_runtime_installer import IRuntimeInstaller


class MlxRuntimeInstaller(IRuntimeInstaller):
    """About 120 MB; not tried on a Mac yet."""

    MSG_STEP_FAILED: str = "Installation step failed"
    MSG_INSTALLED: str = "Inworld installed"
    MSG_REMOVED: str = "Inworld removed"

    def __init__(
        self,
        locator: MlxRuntimeLocator | None = None,
        run_command: Callable[[list[str]], int] | None = None,
        opener: Callable[[str], bytes] | None = None,
    ) -> None:
        """run_command and opener are replaced in tests."""
        try:
            self.__m_locator: MlxRuntimeLocator = locator or MlxRuntimeLocator()
            self.__m_run: Callable[[list[str]], int] = run_command or VisibleCommandRunner.s_Run
            self.__m_fetcher: VerifiedFileFetcher = VerifiedFileFetcher(opener)
        except Exception as exc:
            raise RuntimeError("Failed to initialize MlxRuntimeInstaller") from exc
        finally:
            pass

    def m_install(self) -> ServiceResult[bool]:
        """Install MLX, then the licence, the program file and the weights."""
        try:
            package = f"mlx=={InferenceConstants.MLX_VERSION}"
            if self.__m_run([sys.executable, "-m", "pip", "install", package]) != 0:
                message = f"{self.MSG_STEP_FAILED}: {package}"
                return ServiceResult.s_Err(message, StatusCode.ERROR, False)
            folder = self.__m_locator.m_get_dir()
            wanted = [("", name, "") for name in InferenceConstants.MLX_LICENSE_FILES]
            wanted += [
                (InferenceConstants.MLX_BUILD, name, digest)
                for name, digest in InferenceConstants.MLX_FILES
            ]
            for place, name, digest in wanted:
                base = f"{InferenceConstants.MLX_URL_PREFIX}{InferenceConstants.MLX_REVISION}"
                url = f"{base}/{place}{name}"
                if digest:
                    fetched = self.__m_fetcher.m_fetch(url, digest, folder / name)
                else:  # a licence text: nothing runs it and it has no pin
                    fetched = self.__m_fetcher.m_fetch_unpinned(url, folder / name)
                if fetched.m_is_err():
                    message = f"{self.MSG_STEP_FAILED}: {fetched.m_get_message()}"
                    return ServiceResult.s_Err(message, StatusCode.ERROR, False)
            return ServiceResult.s_Ok(True, self.MSG_INSTALLED)
        except Exception as exc:
            return ServiceResult.s_Err(f"{self.MSG_STEP_FAILED}: {exc}", StatusCode.ERROR, False)
        finally:
            pass

    def m_verify(self) -> ServiceResult[bool]:
        """Check the files against their pins and that the mlx package is there, as the app does."""
        try:
            probed = self.__m_locator.m_probe()
            state = probed.m_get_data()
            if state is None or not state.m_installed:
                reason = state.m_reason if state is not None else probed.m_get_message()
                return ServiceResult.s_Err(reason, StatusCode.ERROR, False)
            return ServiceResult.s_Ok(True, self.MSG_INSTALLED)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass

    def m_remove(self) -> ServiceResult[bool]:
        """Delete the downloaded files; the mlx package stays."""
        try:
            folder = self.__m_locator.m_get_dir()
            if folder.is_dir():
                if folder.name != InferenceConstants.MLX_DIR:
                    return ServiceResult.s_Err(
                        f"{InferenceConstants.MSG_NOT_REMOVING} {folder}", StatusCode.ERROR, False
                    )
                shutil.rmtree(folder)
            return ServiceResult.s_Ok(True, self.MSG_REMOVED)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass
