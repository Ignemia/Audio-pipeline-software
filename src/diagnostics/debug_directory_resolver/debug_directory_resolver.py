"""Resolves the untracked debug directory: --debug-dir > environment variable > repo default."""

from collections.abc import Mapping, Sequence
from pathlib import Path

from src.diagnostics.diagnostics_constants import DiagnosticsConstants
from src.dsp_core import ServiceResult, StatusCode


class DebugDirectoryResolver:
    """Same priority order as the settings path resolver; creates directories only on request."""

    @staticmethod
    def s_Resolve(cli_dir: Path | None, env: Mapping[str, str], repo_root: Path) -> Path:
        """Pick the probe root without touching the filesystem."""
        try:
            if cli_dir is not None:
                return cli_dir.expanduser().resolve()
            env_value = (
                env.get(DiagnosticsConstants.ENV_DEBUG_DIR, "").strip()
                or env.get(DiagnosticsConstants.FORMER_ENV_DEBUG_DIR, "").strip()
            )
            if env_value:
                return Path(env_value).expanduser().resolve()
            return repo_root / DiagnosticsConstants.DEFAULT_DIR_NAME
        except Exception:
            return repo_root / DiagnosticsConstants.DEFAULT_DIR_NAME
        finally:
            pass

    @staticmethod
    def s_EnsureLayout(root: Path, subdirs: Sequence[str]) -> ServiceResult[Path]:
        """Create the root and exactly the given subdirectories; ERROR result when not writable."""
        try:
            root.mkdir(parents=True, exist_ok=True)
            for name in subdirs:
                (root / name).mkdir(parents=True, exist_ok=True)
            return ServiceResult.s_Ok(root)
        except OSError as exc:
            return ServiceResult.s_Err(
                f"Debug directory not writable: {root}: {exc}", code=StatusCode.ERROR
            )
        except Exception as exc:
            return ServiceResult.s_Err(f"Debug directory setup failed: {exc}")
        finally:
            pass
