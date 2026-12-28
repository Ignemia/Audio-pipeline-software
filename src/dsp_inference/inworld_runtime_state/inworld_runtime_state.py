"""Whether the Inworld runtime is installed on this computer, and if not, why."""


class InworldRuntimeState:
    """The default is "nothing known": not installed, without a reason or a command."""

    def __init__(
        self,
        installed: bool = False,
        reason: str = "",
        version: str = "",
        install_command: str = "",
    ) -> None:
        """reason is empty when installed; install_command installs it on this kind of PC."""
        try:
            self.m_installed: bool = installed
            self.m_reason: str = reason
            self.m_version: str = version
            self.m_install_command: str = install_command
        except Exception as exc:
            raise RuntimeError("Failed to initialize InworldRuntimeState") from exc
        finally:
            pass

    def m_to_dict(self) -> dict[str, object]:
        """API form."""
        try:
            return {
                "installed": self.m_installed,
                "reason": self.m_reason,
                "version": self.m_version,
                "install_command": self.m_install_command,
            }
        except Exception:
            return {}
        finally:
            pass
