"""Global setting game_warning (M16): on by default, saved, and only true or false."""

import re
from pathlib import Path

from src.config import GlobalSettingsModel, SettingsJsonKeys

DEFAULTS = (
    Path(__file__).resolve().parents[2]
    / "frontend"
    / "webapp"
    / "src"
    / "constants"
    / "pipelineDefaults.ts"
)


class TestGameWarningSetting:
    """ "Don't warn me again" must survive a restart and be reversible."""

    def test_round_trip(self) -> None:
        """Default on, off survives cloning and saving, unrelated updates keep it."""
        try:
            key = SettingsJsonKeys.GAME_WARNING
            settings = GlobalSettingsModel()
            assert settings.m_is_game_warning_enabled() and settings.m_to_dict()[key] is True
            off = settings.m_with_updates({key: False}).m_get_data()
            assert off is not None and not off.m_is_game_warning_enabled()
            assert not off.m_clone().m_is_game_warning_enabled()
            loaded = GlobalSettingsModel.s_FromDict(off.m_to_dict()).m_get_data()
            assert loaded is not None and not loaded.m_is_game_warning_enabled()
            other = off.m_with_updates({SettingsJsonKeys.APP_MODE: "adv"}).m_get_data()
            assert other is not None and not other.m_is_game_warning_enabled()
        except Exception:
            raise
        finally:
            pass

    def test_older_files_and_bad_values(self) -> None:
        """A file without the key warns; text is refused."""
        try:
            old = GlobalSettingsModel().m_to_dict()
            del old[SettingsJsonKeys.GAME_WARNING]
            loaded = GlobalSettingsModel.s_FromDict(old).m_get_data()
            assert loaded is not None and loaded.m_is_game_warning_enabled()
            assert GlobalSettingsModel().m_with_updates({"game_warning": "no"}).m_is_err()
        except Exception:
            raise
        finally:
            pass

    def test_gui_default_matches(self) -> None:
        """The webapp starts with the same value."""
        try:
            found = re.search(r"gameWarning: (\w+),", DEFAULTS.read_text(encoding="utf-8"))
            assert found is not None and found.group(1) == "true"
        except Exception:
            raise
        finally:
            pass
