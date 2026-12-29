"""Linux and macOS keep the settings in ~/.SimplyVoice and fetch them from the old places."""

import json
import sys
from pathlib import Path

import pytest

from src.app.app_launch_options import AppLaunchOptions
from src.app.launch_storage_factory import LaunchStorageFactory
from src.common import AtomicFileWriter
from src.config import (
    DefaultDocumentSource,
    DefaultSettingsFactory,
    EnvironmentConstants,
    FolderMoveOutcome,
    RuntimeEnvironmentMode,
    SettingsFolderMigrator,
    StorageConstants,
)

SETTINGS = StorageConstants.SETTINGS_FILENAME
BACKUP = f"{SETTINGS}{StorageConstants.BACKUP_SUFFIX}"
NAME = StorageConstants.APP_DIR_NAME
FORMER = StorageConstants.FORMER_APP_DIR_NAME
MARKER = StorageConstants.FOLDER_COPIED_MARKER
HOME_FOLDER = ".SimplyVoice"
# platform, XDG_CONFIG_HOME below the home folder, where the old version kept its folders
PLACES = [
    ("linux", "", ".config"),
    ("linux", "xdg", "xdg"),
    ("darwin", "", "Library/Application Support"),
]


def Simulate_Platform(
    home: Path, monkeypatch: pytest.MonkeyPatch, platform: str, xdg: str
) -> bool:
    """Pretend to run on this system with a temporary home folder."""
    try:
        monkeypatch.setattr(sys, "platform", platform)
        monkeypatch.setattr(Path, "home", staticmethod(lambda: home))
        for name in (
            StorageConstants.ENV_CONFIG_DIR,
            StorageConstants.FORMER_ENV_CONFIG_DIR,
            StorageConstants.ENV_XDG_CONFIG_HOME,
        ):
            monkeypatch.delenv(name, raising=False)
        if xdg:
            monkeypatch.setenv(StorageConstants.ENV_XDG_CONFIG_HOME, str(home / xdg))
        return True
    except Exception:
        raise
    finally:
        pass


def Settings_Text(buffer_size: int) -> str:
    """A complete settings file with a value that tells the folders apart."""
    try:
        document = DefaultSettingsFactory.s_CreateDefaultDocument().m_to_dict()
        text = json.loads(json.dumps(document))
        text["global"]["buffer_size"] = buffer_size
        return json.dumps(text)
    except Exception:
        raise
    finally:
        pass


def Write_Folder(folder: Path, files: dict[str, str]) -> Path:
    """Create a settings folder with these files."""
    try:
        folder.mkdir(parents=True)
        for name, text in files.items():
            (folder / name).write_text(text, encoding="utf-8")
        return folder
    except Exception:
        raise
    finally:
        pass


def Read_Folder(folder: Path) -> dict[str, str]:
    """Return every file of the folder."""
    try:
        return {p.name: p.read_text(encoding="utf-8") for p in folder.iterdir() if p.is_file()}
    except Exception:
        raise
    finally:
        pass


def Start_App(home: Path, test_env: bool = False, config_dir: Path | None = None) -> Path:
    """Return the settings file a start of the app would load."""
    try:
        mode = (
            RuntimeEnvironmentMode.IMPLEMENTED_ONLY
            if test_env
            else RuntimeEnvironmentMode.FULL_WORKSTATION
        )
        options = AppLaunchOptions(m_config_dir=config_dir, m_environment_mode=mode)
        repo = LaunchStorageFactory(options, home).m_create_settings_repository(
            DefaultDocumentSource()
        )
        return Path(repo.m_get_location_descriptor())
    except Exception:
        raise
    finally:
        pass


class TestSettingsHomeMove:
    """The one-time copy from the operating system's folders to ~/.SimplyVoice."""

    @pytest.mark.parametrize("test_env", [False, True])
    @pytest.mark.parametrize(("platform", "xdg", "base"), PLACES)
    def test_everything_is_copied_and_the_old_folder_stays(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        platform: str,
        xdg: str,
        base: str,
        test_env: bool,
    ) -> None:
        """Settings, backup and kept older files arrive; the newer old folder wins."""
        try:
            Simulate_Platform(tmp_path, monkeypatch, platform, xdg)
            scope = EnvironmentConstants.TEST_ENV_CONFIG_SUBDIR if test_env else ""
            files = {
                SETTINGS: Settings_Text(1024),
                BACKUP: Settings_Text(512),
                "settings.v4.json": "older",
                MARKER: "",
            }
            old = Write_Folder(tmp_path / base / NAME / scope, files)
            Write_Folder(tmp_path / base / FORMER / scope, {SETTINGS: Settings_Text(256)})
            location = Start_App(tmp_path, test_env)
            assert location == (tmp_path / HOME_FOLDER / scope / SETTINGS).resolve()
            assert Read_Folder(location.parent) == files
            assert Read_Folder(old) == files
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(("platform", "xdg", "base"), PLACES)
    def test_the_former_name_in_the_old_place_is_found(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        platform: str,
        xdg: str,
        base: str,
    ) -> None:
        """Somebody who never started a SimplyVoice version keeps the ResonantAudio settings."""
        try:
            Simulate_Platform(tmp_path, monkeypatch, platform, xdg)
            files = {SETTINGS: Settings_Text(256)}
            old = Write_Folder(tmp_path / base / FORMER, files)
            location = Start_App(tmp_path)
            assert location.parent == (tmp_path / HOME_FOLDER).resolve()
            assert location.read_text(encoding="utf-8") == files[SETTINGS]
            assert Read_Folder(old) == files
        except Exception:
            raise
        finally:
            pass

    def test_settings_already_in_the_home_folder_are_never_replaced(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The old place is ignored once the new folder has settings."""
        try:
            Simulate_Platform(tmp_path, monkeypatch, "linux", "")
            Write_Folder(tmp_path / ".config" / NAME, {SETTINGS: Settings_Text(1024)})
            mine = {SETTINGS: Settings_Text(128)}
            Write_Folder(tmp_path / HOME_FOLDER, mine)
            assert Start_App(tmp_path).read_text(encoding="utf-8") == mine[SETTINGS]
        except Exception:
            raise
        finally:
            pass

    def test_deleted_settings_do_not_come_back_from_the_older_name(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A marker without settings in the newer old folder ends the search there."""
        try:
            Simulate_Platform(tmp_path, monkeypatch, "linux", "")
            Write_Folder(tmp_path / ".config" / NAME, {MARKER: ""})
            Write_Folder(tmp_path / ".config" / FORMER, {SETTINGS: Settings_Text(256)})
            assert not Start_App(tmp_path).exists()
        except Exception:
            raise
        finally:
            pass

    def test_a_failed_copy_keeps_using_the_old_place(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """No defaults take the place of settings that could not be copied."""
        try:
            Simulate_Platform(tmp_path, monkeypatch, "linux", "")
            old = Write_Folder(tmp_path / ".config" / NAME, {SETTINGS: Settings_Text(1024)})

            def Fail_Write(*_unused_args: object) -> bool:
                """Simulate a read-only home folder."""
                raise OSError("read only")

            monkeypatch.setattr(AtomicFileWriter, "s_Write", staticmethod(Fail_Write))
            assert Start_App(tmp_path) == (old / SETTINGS).resolve()
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("platform", ["linux", "darwin"])
    def test_a_chosen_folder_stays_exactly_that_folder(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, platform: str
    ) -> None:
        """--config-dir and the environment variable are unchanged and receive no copy."""
        try:
            Simulate_Platform(tmp_path, monkeypatch, platform, "")
            Write_Folder(tmp_path / ".config" / NAME, {SETTINGS: Settings_Text(1024)})
            chosen = tmp_path / "chosen"
            assert Start_App(tmp_path, config_dir=chosen).parent == chosen.resolve()
            monkeypatch.setenv(StorageConstants.ENV_CONFIG_DIR, str(chosen))
            assert Start_App(tmp_path).parent == chosen.resolve()
            assert not chosen.exists()
            assert not (tmp_path / HOME_FOLDER).exists()
        except Exception:
            raise
        finally:
            pass

    def test_a_marker_in_the_old_folder_does_not_end_a_halted_copy(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The old folder's own marker is not copied, so a stop before the settings is repeated."""
        try:
            files = {SETTINGS: "mine", "settings.v4.json": "older", MARKER: ""}
            old = Write_Folder(tmp_path / "old", files)
            new = tmp_path / "new"
            write = AtomicFileWriter.s_Write

            def Stop_At_Settings(target: Path, payload: bytes, temp: Path | None = None) -> bool:
                """Fail when the settings file is due, as a full disk would."""
                if target.name == SETTINGS:
                    raise OSError("disk full")
                return write(target, payload, temp)

            def Keep_Files(_path: Path) -> bool:
                """Leave the half copy in place, as a power cut would."""
                return False

            with monkeypatch.context() as patch:
                patch.setattr(AtomicFileWriter, "s_Write", staticmethod(Stop_At_Settings))
                patch.setattr(AtomicFileWriter, "s_Remove", staticmethod(Keep_Files))
                assert SettingsFolderMigrator.s_Migrate(old, new).m_is_err()
            assert not (new / MARKER).exists()
            moved = SettingsFolderMigrator.s_Migrate(old, new).m_get_data()
            assert moved is FolderMoveOutcome.COPIED
            assert Read_Folder(new) == files
        except Exception:
            raise
        finally:
            pass

    def test_windows_keeps_its_folder(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """LOCALAPPDATA/SimplyVoice stays, and nothing appears in the home folder."""
        try:
            Simulate_Platform(tmp_path, monkeypatch, "win32", "")
            local = tmp_path / "local"
            monkeypatch.setenv(StorageConstants.ENV_LOCALAPPDATA, str(local))
            assert Start_App(tmp_path) == (local / NAME / SETTINGS).resolve()
            assert not (tmp_path / HOME_FOLDER).exists()
        except Exception:
            raise
        finally:
            pass
