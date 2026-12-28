"""Unit tests for DebugDirectoryResolver (priority and lazy layout)."""

from pathlib import Path

from src.diagnostics import DebugDirectoryResolver, DiagnosticsConstants


class TestDebugDirectoryResolver:
    """T-4003-01: --debug-dir beats the env var beats <repo>/debug_probes."""

    def test_priority_cli_env_default(self, tmp_path: Path) -> None:
        """Resolution order is CLI flag, then SIMPLY_VOICE_DEBUG_DIR, then the repo default."""
        try:
            repo = tmp_path / "repo"
            cli = tmp_path / "cli"
            env_dir = tmp_path / "env"
            env = {DiagnosticsConstants.ENV_DEBUG_DIR: str(env_dir)}
            assert DebugDirectoryResolver.s_Resolve(cli, env, repo) == cli.resolve()
            assert DebugDirectoryResolver.s_Resolve(None, env, repo) == env_dir.resolve()
            default = DebugDirectoryResolver.s_Resolve(None, {}, repo)
            assert default == repo / DiagnosticsConstants.DEFAULT_DIR_NAME
            blank = {DiagnosticsConstants.ENV_DEBUG_DIR: "  "}
            assert DebugDirectoryResolver.s_Resolve(None, blank, repo) == default
        except Exception:
            raise
        finally:
            pass

    def test_the_former_variable_counts_when_the_new_one_is_not_set(
        self, tmp_path: Path
    ) -> None:
        """RESONANT_AUDIO_DEBUG_DIR is still read; SIMPLY_VOICE_DEBUG_DIR wins over it."""
        try:
            former = tmp_path / "former"
            newer = tmp_path / "newer"
            env = {DiagnosticsConstants.FORMER_ENV_DEBUG_DIR: str(former)}
            assert DebugDirectoryResolver.s_Resolve(None, env, tmp_path) == former.resolve()
            env[DiagnosticsConstants.ENV_DEBUG_DIR] = str(newer)
            assert DebugDirectoryResolver.s_Resolve(None, env, tmp_path) == newer.resolve()
        except Exception:
            raise
        finally:
            pass

    def test_resolve_touches_no_filesystem(self, tmp_path: Path) -> None:
        """Resolving alone never creates a directory."""
        try:
            DebugDirectoryResolver.s_Resolve(None, {}, tmp_path)
            assert not (tmp_path / DiagnosticsConstants.DEFAULT_DIR_NAME).exists()
        except Exception:
            raise
        finally:
            pass

    def test_ensure_layout_creates_only_requested_subdirs(self, tmp_path: Path) -> None:
        """s_EnsureLayout creates the root and exactly the requested subdirectories."""
        try:
            root = tmp_path / "probes"
            res = DebugDirectoryResolver.s_EnsureLayout(
                root, (DiagnosticsConstants.TELEMETRY_SUBDIR, DiagnosticsConstants.SAMPLES_SUBDIR)
            )
            assert res.m_is_ok()
            assert (root / DiagnosticsConstants.TELEMETRY_SUBDIR).is_dir()
            assert (root / DiagnosticsConstants.SAMPLES_SUBDIR).is_dir()
            assert not (root / DiagnosticsConstants.LOGS_SUBDIR).exists()
        except Exception:
            raise
        finally:
            pass

    def test_ensure_layout_reports_unwritable_root(self, tmp_path: Path) -> None:
        """A root below a regular file returns an ERROR result instead of raising."""
        try:
            blocker = tmp_path / "file.txt"
            blocker.write_text("x", encoding="utf-8")
            res = DebugDirectoryResolver.s_EnsureLayout(blocker / "sub", ("logs",))
            assert res.m_is_err()
        except Exception:
            raise
        finally:
            pass
