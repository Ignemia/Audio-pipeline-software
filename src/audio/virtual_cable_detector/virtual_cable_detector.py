"""Classifies playback and microphone endpoints that belong to virtual audio devices."""

import re

from src.audio.enums import VirtualOutputSource
from src.audio.virtual_cable_constants import VirtualCableConstants


class VirtualCableDetector:
    """Recognises virtual cables by name and merges the user's own flagged devices."""

    def __init__(self) -> None:
        """Compile the case-insensitive name patterns once."""
        try:
            self.__m_playback_patterns: tuple[re.Pattern[str], ...] = tuple(
                re.compile(pat, re.IGNORECASE)
                for pat in VirtualCableConstants.PLAYBACK_NAME_PATTERNS
            )
            microphone_only = tuple(
                re.compile(pat, re.IGNORECASE)
                for pat in VirtualCableConstants.MICROPHONE_NAME_PATTERNS
            )
            self.__m_microphone_patterns: tuple[re.Pattern[str], ...] = (
                self.__m_playback_patterns + microphone_only
            )
        except Exception as exc:
            raise RuntimeError(f"Failed initializing VirtualCableDetector: {exc}") from exc
        finally:
            pass

    def m_is_auto_virtual(self, device_name: str) -> bool:
        """Return True when the device name matches a known virtual-cable pattern."""
        try:
            name = device_name or ""
            return any(pat.search(name) is not None for pat in self.__m_playback_patterns)
        except Exception:
            return False
        finally:
            pass

    def m_is_virtual_microphone(self, device_name: str) -> bool:
        """Return True when a capture device is a virtual microphone, judged by its name."""
        try:
            name = device_name or ""
            return any(pat.search(name) is not None for pat in self.__m_microphone_patterns)
        except Exception:
            return False
        finally:
            pass

    def m_get_source(
        self, device_name: str, user_flagged: tuple[str, ...]
    ) -> VirtualOutputSource | None:
        """Return AUTO or USER for a virtual input, None for an ordinary device (auto wins)."""
        try:
            if self.m_is_auto_virtual(device_name):
                return VirtualOutputSource.AUTO
            if device_name in user_flagged:
                return VirtualOutputSource.USER
            return None
        except Exception:
            return None
        finally:
            pass

    @staticmethod
    def s_NormalizeFlags(names: object) -> tuple[str, ...]:
        """Trim, de-duplicate (order kept) and cap a user-flagged name list."""
        try:
            if not isinstance(names, (list, tuple)):
                return ()
            seen: list[str] = []
            for raw in names:
                name = raw.strip() if isinstance(raw, str) else ""
                if name and name not in seen:
                    seen.append(name)
            return tuple(seen[: VirtualCableConstants.MAX_USER_FLAGGED])
        except Exception:
            return ()
        finally:
            pass
