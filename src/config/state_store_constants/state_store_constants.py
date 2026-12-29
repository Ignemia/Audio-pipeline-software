"""Thread timer naming, debounce bounds, and state store diagnostic messages."""

from src.config.storage_constants import StorageConstants


class StateStoreConstants:
    """Thread timer naming, debounce bounds, and state store diagnostic messages."""

    DEBOUNCE_TIMER_NAME: str = "SimplyVoiceSettingsAutosave"
    AUTOSAVE_DEBOUNCE_SEC: float = 0.25
    MIN_DEBOUNCE_SEC: float = 0.01
    AUTOSAVE_RETRY_SEC: float = 5.0  # doubled after every failure
    AUTOSAVE_RETRY_MAX_SEC: float = 300.0
    MSG_INITIALIZED: str = "Pipeline state store initialized"
    MSG_LOAD_FAILED: str = "Settings could not be loaded"
    MSG_NOTHING_SAVED: str = (
        "Your saved settings could not be read, so the app runs with the default settings and "
        "saves no changes. No file was overwritten. Close the program that uses them, for "
        "example a backup or a virus scanner, and start the app again."
    )
    MSG_UPDATE_FAILED: str = "The settings change failed"
    MSG_GLOBAL_FAILED: str = "Changing the settings failed"
    MSG_GLOBAL_NOT_APPLIED: str = "The settings could not be changed"
    MSG_NODE_FAILED: str = "Changing the settings of the filter failed"
    MSG_GRAPH_FAILED: str = "Saving the wiring failed"
    MSG_POSITIONS_FAILED: str = "Saving the canvas layout failed"
    MSG_AUDITION_FAILED: str = "Saving what you listen to failed"
    MSG_REPLACE_FAILED: str = "Replacing the settings failed"
    MSG_RESET_FAILED: str = "Resetting the settings failed"
    MSG_IMPORT_FAILED: str = "Importing the settings failed"
    MSG_APPLY_FAILED: str = "Applying the settings failed"
    MSG_APPLY_IMPORTED_FAILED: str = "Applying the imported settings failed"
    MSG_ROUTING_FAILED: str = "Changing the output device failed"
    MSG_FLUSH_FAILED: str = "Saving the settings failed"
    MSG_AUTOSAVE_FAILED: str = "The changed settings could not be saved yet"
    MSG_SHUTDOWN_FAILED: str = "The settings could not be saved at the end"
    MSG_GLOBAL_UPDATED: str = "The settings were changed"
    MSG_NODE_UPDATED: str = "The settings of the filter were changed"
    MSG_GRAPH_UPDATED: str = "The wiring was changed"
    MSG_LAYOUT_UPDATED: str = "The places of the cards were saved"
    MSG_AUDITION_UPDATED: str = "What you listen to was saved"
    MSG_REPLACED: str = "The settings were replaced and saved"
    MSG_RESET_OK: str = "All settings have their first values again"
    MSG_DETECTOR_NOT_PREPARED: str = "The speech detector could not be loaded"
    MSG_NODE_PARAMS_NOT_APPLIED: str = "The settings of the filters could not be used"
    MSG_SAVED_PARAMS_REJECTED: str = (
        "Some saved values could not be used, so the filters have their usual values there"
    )
    MSG_SAVED_CURVE_NOT_USED: str = (
        "the saved equalizer curve could not be used, so the equalizer starts flat"
    )
    MSG_RUNTIME_NOT_APPLIED: str = (
        "The audio could not take over all settings. Try again; if that does not help, restart "
        "the app"
    )
    MSG_NOT_PUT_BACK: str = (
        "the audio could not go back to the saved settings either; restart the app"
    )
    # Bound for the whole-document node apply (clear + reset + batch of every node) handed to the
    # DSP worker. Worst caller wait is this plus CLAIMED_GRACE_S (2.0 s).
    NODE_APPLY_TIMEOUT_S: float = 2.0
    MSG_AUDITION_NOT_APPLIED: str = "What you listen to could not be changed"
    MSG_FLUSHED: str = StorageConstants.MSG_SAVED_OK
    MSG_SHUTDOWN_OK: str = "Pipeline state store shut down cleanly"
    MSG_RUNTIME_HYDRATED: str = "The audio runs with your settings"
    MSG_SAVED_MIC_MISSING_PREFIX: str = "Your saved microphone was not found:"
    MSG_SAVED_MIC_FALLBACK_SUFFIX: str = "the microphone that Windows uses is taken instead"
    MSG_SAVED_MIC_AWAITED_SUFFIX: str = "the app waits until it is plugged in again"
    MSG_DEVICE_SCAN_FAILED: str = "The audio devices could not be listed"
    MSG_DEVICE_LOOKUP_FAILED: str = "The microphone could not be looked up"
    MSG_NODE_NOT_RESET: str = "the filter could not be reset"
    MSG_NODE_BROKE: str = "the filter could not take its saved settings"
    MSG_NODE_NOT_SWITCHED: str = "on/off or the mode could not be set"
    MSG_SAVED_GRAPH_REJECTED_PREFIX: str = "Your saved wiring could not be used"
    MSG_SAVED_GRAPH_RESTORED_SUFFIX: str = "the wiring of a new setup is used instead"
    MSG_SOLO_NOT_RESET: str = "The filters for listening to yourself could not be reset"
    MSG_SPEAKER_CAPTURE: str = "The echo canceller runs without the sound of the speakers"
    MSG_WIRING_NOT_APPLIED: str = "The wiring could not be used"
    MSG_OUTPUTS_NOT_SET_UP: str = "The output devices could not be set up again"
    MSG_MONITOR_NOT_MOVED: str = "Listening to yourself could not be moved to another output"
    MSG_MONITOR_NAME_STR: str = "The name of the output for listening to yourself must be a text"
    MSG_MIC_NOT_FOUND: str = (
        "The microphone '{mic}' was not found. Plug it in, or choose another one"
    )
    MSG_MODE_REFUSED: str = "{} refused the app mode, so it was not changed"
    MSG_NODES_NOT_REVERTED: str = "These filters could not go back to their former settings: {}"
    MSG_ENGINE_NOT_REVERTED: str = "The former audio settings could not be used again: {}"
    MSG_ENGINE_RECONF_WARN_PREFIX: str = "The audio does not run with your saved settings"

