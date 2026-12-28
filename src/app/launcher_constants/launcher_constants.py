"""CLI argument flags, help strings, and launcher diagnostic constants."""

from src.config import EnvironmentConstants


class LauncherConstants:
    """CLI argument flags, help strings, and launcher diagnostic constants."""

    FLAG_CONFIG_DIR: str = "--config-dir"
    DEST_CONFIG_DIR: str = "config_dir"
    HELP_CONFIG_DIR: str = "Custom directory path for local user settings.json persistence"
    FLAG_NO_PERSIST: str = "--no-persist"
    DEST_NO_PERSIST: str = "no_persist"
    HELP_NO_PERSIST: str = "Run with ephemeral in-memory settings without reading or writing disk"
    FLAG_TEST_ENV: str = EnvironmentConstants.CLI_FLAG_TEST_ENV
    FLAG_IMPLEMENTED_ONLY: str = EnvironmentConstants.CLI_FLAG_IMPLEMENTED_ONLY
    DEST_TEST_ENV: str = "test_env"
    HELP_TEST_ENV: str = (
        "Launch isolated implemented-only testing environment (locks unimplemented DSP stubs)"
    )
    COMPARE_PAGE_HASH: str = "#compare"  # the webapp's address of the Compare page
    MSG_SETTINGS_LOAD_ERR: str = "Settings load warning"
    MSG_SETTINGS_STORAGE: str = "Settings storage"
    MSG_ENV_MODE: str = "Environment mode"
    MSG_ENGINE_START_ERR: str = "Audio engine did not start"
