"""Command line of the Inworld runtime: picks the installer of this platform."""

import sys

from src.common import ServiceActionCli
from src.dsp_inference import InferenceDeviceCatalog
from tools.inworld_runtime.i_runtime_installer import IRuntimeInstaller
from tools.inworld_runtime.inworld_runtime_installer import InworldRuntimeInstaller
from tools.inworld_runtime.mlx_runtime_installer import MlxRuntimeInstaller


class InworldRuntimeCli:
    """A Mac with an Apple chip gets the MLX files; everything else the CUDA environment."""

    TOOL: str = "inworld_runtime"

    @staticmethod
    def s_Installer() -> IRuntimeInstaller:
        """Return the installer for this computer."""
        try:
            if InferenceDeviceCatalog.s_IsApple():
                return MlxRuntimeInstaller()
            return InworldRuntimeInstaller()
        except Exception as exc:
            raise RuntimeError(f"No Inworld installer: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Main(argv: list[str]) -> int:
        """CLI entry point."""
        try:
            installer = InworldRuntimeCli.s_Installer()
            actions = {
                "install": installer.m_install,
                "verify": installer.m_verify,
                "remove": installer.m_remove,
            }
            return ServiceActionCli.s_Main(argv, InworldRuntimeCli.TOOL, actions)
        except Exception as exc:
            print(f"Inworld runtime command failed: {exc}", file=sys.stderr)
            return 1
        finally:
            pass
