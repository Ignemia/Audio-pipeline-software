"""The small programs that the runtime installers start in another interpreter or process."""

import subprocess
import sys
from pathlib import Path
from unittest.mock import Mock

import pytest

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_inference import InferenceConstants, WindowsMlCatalog
from tools.inworld_runtime import InworldRuntimeInstaller
from tools.inworld_runtime.inworld_weights_downloader import InworldWeightsDownloader
from tools.npu_runtime import NpuRuntimeInstaller
from tools.npu_runtime.npu_part_installer import NpuPartInstaller


class TestRuntimeInstallScripts:
    """Nothing is downloaded: the libraries that would do it are scripted."""

    @pytest.mark.parametrize("installer", [InworldRuntimeInstaller, NpuRuntimeInstaller])
    def test_the_last_step_is_a_program_that_starts(
        self, installer: type[InworldRuntimeInstaller] | type[NpuRuntimeInstaller]
    ) -> None:
        """Run without arguments it only says how it is used."""
        try:
            _, script, *arguments = installer().m_get_steps()[-1]
            assert Path(script).is_file() and arguments
            ended = subprocess.run(
                [sys.executable, script], capture_output=True, text=True, check=False
            )
            assert ended.returncode == 1 and ended.stderr.startswith("Usage: ")
        except Exception:
            raise
        finally:
            pass

    def test_the_weights_come_from_the_fixed_revision(self) -> None:
        """The arguments of the step reach the hub; a failed download is an exit code."""
        try:
            _, _, *arguments = InworldRuntimeInstaller().m_get_steps()[-1]
            hub = Mock()
            assert InworldWeightsDownloader.s_Main(arguments, lambda _: hub) == 0
            hub.hf_hub_download.assert_called_once_with(
                InferenceConstants.INWORLD_REPO_ID,
                InferenceConstants.INWORLD_WEIGHTS_FILE,
                revision=InferenceConstants.INWORLD_WEIGHTS_REVISION,
            )
            hub.hf_hub_download.side_effect = OSError("offline")
            assert InworldWeightsDownloader.s_Main(arguments, lambda _: hub) == 1
        except Exception:
            raise
        finally:
            pass

    def test_the_npu_part_is_asked_for_by_name(self) -> None:
        """Windows' answer becomes the exit code."""
        try:
            _, _, *arguments = NpuRuntimeInstaller().m_get_steps()[-1]
            catalog = Mock(spec=WindowsMlCatalog)
            catalog.m_install.return_value = ServiceResult.s_Ok(True, "")
            assert NpuPartInstaller.s_Main(arguments, catalog) == 0
            catalog.m_install.assert_called_once_with(InferenceConstants.OPENVINO_PROVIDER)
            catalog.m_install.return_value = ServiceResult.s_Err("no", StatusCode.ERROR, False)
            assert NpuPartInstaller.s_Main(arguments, catalog) == 1
        except Exception:
            raise
        finally:
            pass
