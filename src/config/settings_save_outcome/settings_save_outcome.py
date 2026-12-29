"""Descriptor returned by ISettingsRepository.m_save()."""


class SettingsSaveOutcome:
    """What a successful save has to tell."""

    def __init__(self, notice: str = "") -> None:
        """notice is shown to the user (another file was in the way); "" for nothing to say."""
        try:
            self.__m_notice: str = notice
        except Exception as exc:
            raise ValueError("Failed to initialize SettingsSaveOutcome") from exc
        finally:
            pass

    def m_get_notice(self) -> str:
        """Return what the user should know about this save, or an empty string."""
        try:
            return self.__m_notice
        except Exception:
            return ""
        finally:
            pass
