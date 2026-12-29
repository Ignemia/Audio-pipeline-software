"""The version of the settings files."""


class SettingsVersionConstants:
    """Held here because every reader of a settings file needs it, the node CLIs included."""

    CURRENT_SCHEMA_VERSION: int = 12  # raise it with an upgrade step in src/config
