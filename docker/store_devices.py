"""Save the sound devices that "setup.sh --docker" let the user choose in the app's settings.

The entrypoint gives the chosen devices fixed names in the container; the app opens them by these
names. Runs once in the image, while the app is stopped. Exit 0 when the settings are saved.
"""

import os
from pathlib import Path

from src.config import LocalJsonSettingsRepository, SettingsJsonKeys, StorageConstants

# The variable that holds the chosen device, the setting, and the name in the container.
DEVICES = (
    ("SIMPLY_VOICE_MICROPHONE", SettingsJsonKeys.INPUT_DEVICE_NAME, "microphone"),
    ("SIMPLY_VOICE_VIRTUAL_CABLE", SettingsJsonKeys.MASTER_OUTPUT_DEVICE, "virtual_cable"),
)


def Store_Devices(config_dir: str) -> int:
    """Set both devices, an empty choice as none, and keep every other setting."""
    try:
        repository = LocalJsonSettingsRepository(Path(config_dir))
        loaded = repository.m_load()
        outcome = loaded.m_get_data()
        if loaded.m_is_err() or outcome is None:
            print(f"The settings cannot be read: {loaded.m_get_message()}")
            return 1
        document = outcome.m_get_document()
        patch: dict[str, object] = {SettingsJsonKeys.INPUT_DEVICE_INDEX: None}
        for variable, key, name in DEVICES:
            patch[key] = name if os.environ.get(variable) else ""
        updated = document.m_get_global_settings().m_with_updates(patch)
        settings = updated.m_get_data()
        if updated.m_is_err() or settings is None:
            print(f"The devices are not accepted: {updated.m_get_message()}")
            return 1
        saved = repository.m_save(document.m_with_updates(global_settings=settings))
        if saved.m_is_err():
            print(f"The settings cannot be saved: {saved.m_get_message()}")
            return 1
        print("Saved.")
        return 0
    except Exception as exc:
        print(f"The devices cannot be saved: {exc}")
        return 1
    finally:
        pass


if __name__ == "__main__":
    raise SystemExit(Store_Devices(os.environ[StorageConstants.ENV_CONFIG_DIR]))
