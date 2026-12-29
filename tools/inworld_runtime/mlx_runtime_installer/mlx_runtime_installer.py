"""Fetch Inworld for a Mac with an Apple chip: MLX, files and licences (user command only)."""

import sys
from collections.abc import Callable

from src.common import RepositoryRoot, VerifiedFileFetcher, VisibleCommandRunner
from src.dsp_core import ServiceResult, StatusCode
from src.dsp_inference import InferenceConstants, MlxRuntimeLocator
from tools.inworld_runtime.i_runtime_installer import IRuntimeInstaller
from tools.runtime_install.runtime_install_steps import RuntimeInstallSteps


class MlxRuntimeInstaller(IRuntimeInstaller):
    """About 120 MB; not tried on a Mac yet."""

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
            lock = InferenceConstants.MLX_LOCK_FILE
            path = str(RepositoryRoot.s_Find() / lock)
            install = RuntimeInstallSteps.s_Pip(
                sys.executable, "install", "--require-hashes", "-r", path
            )
            if self.__m_run(install) != 0:
                message = f"{RuntimeInstallSteps.MSG_STEP_FAILED}: {lock}"
                return ServiceResult.s_Err(message, StatusCode.ERROR, False)
            folder = self.__m_locator.m_get_dir()
            base = f"{InferenceConstants.MLX_URL_PREFIX}{InferenceConstants.MLX_REVISION}"
            files = [
                (f"{base}/{name}", folder / name, "")
                for name in InferenceConstants.MLX_LICENSE_FILES
            ]
            files += [
                (f"{base}/{InferenceConstants.MLX_BUILD}{name}", folder / name, digest)
                for name, digest in InferenceConstants.MLX_FILES
            ]
            fetched = RuntimeInstallSteps.s_FetchFiles(self.__m_fetcher, files)
            if fetched.m_is_err():
                return fetched
            return ServiceResult.s_Ok(True, RuntimeInstallSteps.MSG_INWORLD_INSTALLED)
        except Exception as exc:
            message = f"{RuntimeInstallSteps.MSG_STEP_FAILED}: {exc}"
            return ServiceResult.s_Err(message, StatusCode.ERROR, False)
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
            return ServiceResult.s_Ok(True, RuntimeInstallSteps.MSG_INWORLD_INSTALLED)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass

    def m_remove(self) -> ServiceResult[bool]:
        """Delete the downloaded files; the mlx package stays."""
        try:
            folder = self.__m_locator.m_get_dir()
            is_ours = folder.name == InferenceConstants.MLX_DIR
            return RuntimeInstallSteps.s_RemoveFolder(
                folder, is_ours, RuntimeInstallSteps.MSG_INWORLD_REMOVED
            )
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass
