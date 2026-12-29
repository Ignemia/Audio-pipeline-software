"""Takes back what the start said about the microphone once it is no longer true."""

import threading
from collections.abc import Callable

from src.app.launcher_constants import LauncherConstants
from src.audio import AudioEngineService, DeviceDiscoveryService
from src.config import ISettingsReader, SavedInputDeviceResolver, StateStoreConstants


class SolvedWarningCleaner:
    """Removes the warnings about the sound from the settings status, so the page stops too."""

    # Solved once the sound runs, with any microphone.
    SOUND_WARNINGS: tuple[str, ...] = (LauncherConstants.MSG_ENGINE_START_ERR,)
    # Solved once it runs with the microphone of the settings.
    MICROPHONE_WARNINGS: tuple[str, ...] = (
        StateStoreConstants.MSG_SAVED_MIC_MISSING_PREFIX,
        StateStoreConstants.MSG_DEVICE_SCAN_FAILED,
        StateStoreConstants.MSG_DEVICE_LOOKUP_FAILED,
        StateStoreConstants.MSG_ENGINE_RECONF_WARN_PREFIX,
    )

    def __init__(
        self,
        engine: AudioEngineService,
        discovery: DeviceDiscoveryService,
        settings: ISettingsReader,
        drop_warnings: Callable[[tuple[str, ...]], bool],
        write_lock: threading.RLock,
    ) -> None:
        """drop_warnings removes the warnings of the settings status that begin like the given ones.

        write_lock is the gate of everything that opens a sound device.
        """
        try:
            self.__m_engine: AudioEngineService = engine
            self.__m_resolver: SavedInputDeviceResolver = SavedInputDeviceResolver(discovery)
            self.__m_settings: ISettingsReader = settings
            self.__m_drop_warnings: Callable[[tuple[str, ...]], bool] = drop_warnings
            self.__m_lock: threading.RLock = write_lock
        except Exception as exc:
            raise RuntimeError("Failed to initialize SolvedWarningCleaner") from exc
        finally:
            pass

    def __m_runs_with_saved_microphone(self) -> bool:
        """Return True when the running microphone is the one of the settings."""
        try:
            saved = self.__m_settings.m_get_document_snapshot().m_get_global_settings()
            match = self.__m_resolver.m_resolve(saved)
            running = self.__m_engine.m_get_config().m_input_device_index
            return match.m_warning is None and match.m_index == running
        except Exception:
            return False
        finally:
            pass

    def m_run(self) -> bool:
        """Remove what is solved; False while the sound does not run."""
        try:
            with self.__m_lock:
                if not self.__m_engine.m_is_running():
                    return False
                solved = self.SOUND_WARNINGS
                if self.__m_runs_with_saved_microphone():
                    solved += self.MICROPHONE_WARNINGS
                return self.__m_drop_warnings(solved)
        except Exception:
            return False
        finally:
            pass
