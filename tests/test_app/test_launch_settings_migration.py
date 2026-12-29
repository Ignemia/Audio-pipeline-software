"""A start under the new application name finds the settings of the former one."""

import json
import sys
from collections.abc import Callable
from pathlib import Path

import pytest

from src.app.app_launch_options import AppLaunchOptions
from src.app.launch_storage_factory import LaunchStorageFactory
from src.common import AtomicFileWriter
from src.config import (
    DefaultDocumentSource,
    DefaultSettingsFactory,
    EnvironmentConstants,
    RuntimeEnvironmentMode,
    SettingsPathResolver,
    StorageConstants,
)
from src.diagnostics import RuntimeLog

SETTINGS = StorageConstants.SETTINGS_FILENAME


def Save_Old_Settings(user_folder: Path) -> Path:
    """Leave a settings file in the folder of the former name."""
    try:
        old = user_folder / StorageConstants.FORMER_APP_DIR_NAME
        old.mkdir(parents=True)
        (old / SETTINGS).write_text("{}", encoding="utf-8")
        return old
    except Exception:
        raise
    finally:
        pass


@pytest.fixture(name="user_folder")
def User_Folder(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Send every per-user folder of the operating system to a temporary one."""
    try:
        monkeypatch.setattr(sys, "platform", "win32")
        monkeypatch.setenv(StorageConstants.ENV_LOCALAPPDATA, str(tmp_path))
        monkeypatch.delenv(StorageConstants.ENV_CONFIG_DIR, raising=False)
        monkeypatch.delenv(StorageConstants.FORMER_ENV_CONFIG_DIR, raising=False)
        return tmp_path
    except Exception:
        raise
    finally:
        pass


class TestLaunchMigration:
    """The folder a start of the app really uses."""

    @staticmethod
    def s_Location(tmp_path: Path, test_env: bool = False, config_dir: Path | None = None) -> Path:
        """Return the settings file the app would load."""
        try:
            mode = (
                RuntimeEnvironmentMode.IMPLEMENTED_ONLY
                if test_env
                else RuntimeEnvironmentMode.FULL_WORKSTATION
            )
            options = AppLaunchOptions(m_config_dir=config_dir, m_environment_mode=mode)
            repo = LaunchStorageFactory(options, tmp_path).m_create_settings_repository(
                DefaultDocumentSource()
            )
            return Path(repo.m_get_location_descriptor())
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("test_env", [False, True])
    def test_saved_values_survive_the_rename(self, user_folder: Path, test_env: bool) -> None:
        """Normal and test environment settings load from the new folder with their values."""
        try:
            defaults = DefaultSettingsFactory.s_CreateDefaultDocument().m_to_dict()
            document = json.loads(json.dumps(defaults))
            document["global"]["buffer_size"] = 1024
            scope = EnvironmentConstants.TEST_ENV_CONFIG_SUBDIR if test_env else ""
            old = user_folder / StorageConstants.FORMER_APP_DIR_NAME / scope
            old.mkdir(parents=True)
            (old / SETTINGS).write_text(json.dumps(document), encoding="utf-8")
            location = self.s_Location(user_folder, test_env)
            expected = user_folder / StorageConstants.APP_DIR_NAME / scope / SETTINGS
            assert location == expected.resolve()
            assert json.loads(location.read_text("utf-8"))["global"]["buffer_size"] == 1024
        except Exception:
            raise
        finally:
            pass

    def test_failed_copy_keeps_using_the_old_folder(
        self, user_folder: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The user sees their settings even when the new folder cannot be written."""
        try:
            old = Save_Old_Settings(user_folder)

            def Fail_Write(*_unused_args: object) -> bool:
                """Simulate a read-only target directory."""
                raise OSError("read only")

            monkeypatch.setattr(AtomicFileWriter, "s_Write", staticmethod(Fail_Write))
            assert self.s_Location(user_folder) == (old / SETTINGS).resolve()
        except Exception:
            raise
        finally:
            pass

    def test_a_chosen_folder_is_never_filled(
        self, user_folder: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """--config-dir and the variables, new or former, mean exactly that folder."""
        try:
            Save_Old_Settings(user_folder)
            chosen = user_folder / "chosen"
            assert self.s_Location(user_folder, config_dir=chosen).parent == chosen.resolve()
            monkeypatch.setenv(StorageConstants.FORMER_ENV_CONFIG_DIR, str(chosen))
            assert self.s_Location(user_folder).parent == chosen.resolve()
            assert not chosen.exists()
            newer = user_folder / "newer"
            monkeypatch.setenv(StorageConstants.ENV_CONFIG_DIR, str(newer))
            assert SettingsPathResolver.s_ResolveConfigDir() == newer.resolve()
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("fails", [False, True])
    def test_the_outcome_of_the_copy_is_logged_and_printed(
        self,
        user_folder: Path,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
        fails: bool,
    ) -> None:
        """A hidden server leaves the message in the runtime log."""
        try:
            Save_Old_Settings(user_folder)
            logged: list[tuple[str, str]] = []

            def Make_Logger(level: str) -> Callable[..., bool]:
                """Return a stand-in for one level of the runtime log."""

                def Log_Message(
                    message: str, *_unused_args: object, **_unused_kwargs: object
                ) -> bool:
                    """Append logged level and message to the captured list."""
                    logged.append((level, message))
                    return True

                return Log_Message

            def Fail_Write(*_unused_args: object) -> bool:
                """Simulate a read-only target directory."""
                raise OSError("read only")

            monkeypatch.setattr(RuntimeLog, "s_Info", staticmethod(Make_Logger("info")))
            monkeypatch.setattr(RuntimeLog, "s_Error", staticmethod(Make_Logger("error")))
            if fails:
                monkeypatch.setattr(AtomicFileWriter, "s_Write", staticmethod(Fail_Write))
            self.s_Location(user_folder)
            assert [level for level, _ in logged] == ["error" if fails else "info"]
            console = capsys.readouterr()
            assert logged[0][1] in (console.err if fails else console.out)
        except Exception:
            raise
        finally:
            pass

    def test_unreadable_new_folder_without_old_settings_stays_on_new_folder(
        self, user_folder: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """When former folder has no settings, an unreadable new folder does not fall back to it."""
        try:
            current = user_folder / StorageConstants.APP_DIR_NAME
            current.mkdir(parents=True)
            real_stat = Path.stat
            real_lstat = Path.lstat

            def Deny_Current(path: Path, *, follow_symlinks: bool = True) -> object:
                """Simulate PermissionError on every path under SimplyVoice."""
                try:
                    if path.is_relative_to(current):
                        raise PermissionError(f"Access is denied: {path}")
                    return real_stat(path, follow_symlinks=follow_symlinks)
                except Exception:
                    raise
                finally:
                    pass

            def Deny_Current_Lstat(path: Path) -> object:
                """Simulate PermissionError on lstat for every path under SimplyVoice."""
                try:
                    if path.is_relative_to(current):
                        raise PermissionError(f"Access is denied: {path}")
                    return real_lstat(path)
                except Exception:
                    raise
                finally:
                    pass

            with monkeypatch.context() as patch:
                patch.setattr(Path, "stat", Deny_Current)
                patch.setattr(Path, "lstat", Deny_Current_Lstat)
                chosen_path = self.s_Location(user_folder)
            assert chosen_path == (current / SETTINGS).resolve()
        except Exception:
            raise
        finally:
            pass

    def test_marker_write_failure_logs_warning_and_uses_new_folder(
        self,
        user_folder: Path,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        """A StatusCode.WARNING from marker failure logs via RuntimeLog.s_Warning and uses new."""
        try:
            Save_Old_Settings(user_folder)
            original_write = AtomicFileWriter.s_Write
            warnings_logged: list[str] = []

            def Fail_On_Marker(target: Path, payload: bytes, temp: Path | None = None) -> bool:
                """Fail only when writing the copied-from-former-name marker."""
                if target.name == StorageConstants.FOLDER_COPIED_MARKER:
                    raise OSError("marker locked")
                return original_write(target, payload, temp)

            def Capture_Warning(
                message: str, *_unused_args: object, **_unused_kwargs: object
            ) -> bool:
                """Record warning messages sent to RuntimeLog.s_Warning."""
                warnings_logged.append(message)
                return True

            with monkeypatch.context() as patch:
                patch.setattr(AtomicFileWriter, "s_Write", staticmethod(Fail_On_Marker))
                patch.setattr(RuntimeLog, "s_Warning", staticmethod(Capture_Warning))
                chosen_path = self.s_Location(user_folder)
            expected = (user_folder / StorageConstants.APP_DIR_NAME / SETTINGS).resolve()
            assert chosen_path == expected
            assert len(warnings_logged) == 1
            assert "could not be marked" in warnings_logged[0]
            assert warnings_logged[0] in capsys.readouterr().err
        except Exception:
            raise
        finally:
            pass
