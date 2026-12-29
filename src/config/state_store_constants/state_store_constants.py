"""Thread timer naming, debounce bounds, and state store diagnostic messages."""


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
    MSG_GLOBAL_FAILED: str = "Updating the global settings failed"
    MSG_GLOBAL_NOT_APPLIED: str = "Global settings update failed"
    MSG_NODE_FAILED: str = "Updating the node settings failed"
    MSG_GRAPH_FAILED: str = "Saving the graph failed"
    MSG_POSITIONS_FAILED: str = "Saving the canvas layout failed"
    MSG_AUDITION_FAILED: str = "Saving the audition selection failed"
    MSG_REPLACE_FAILED: str = "Replacing the settings failed"
    MSG_RESET_FAILED: str = "Resetting the settings failed"
    MSG_IMPORT_FAILED: str = "Importing the settings failed"
    MSG_APPLY_FAILED: str = "Applying the settings failed"
    MSG_APPLY_IMPORTED_FAILED: str = "Applying the imported settings failed"
    MSG_ROUTING_FAILED: str = "Updating the output routing failed"
    MSG_FLUSH_FAILED: str = "Saving the settings failed"
    MSG_AUTOSAVE_FAILED: str = "The changed settings could not be saved yet"
    MSG_SHUTDOWN_FAILED: str = "Shutting down the settings store failed"
    MSG_GLOBAL_UPDATED: str = "Global settings updated"
    MSG_NODE_UPDATED: str = "Node settings updated"
    MSG_GRAPH_UPDATED: str = "Graph topology updated"
    MSG_LAYOUT_UPDATED: str = "Canvas layout updated"
    MSG_AUDITION_UPDATED: str = "Audition selection persisted"
    MSG_REPLACED: str = "Settings document replaced and persisted"
    MSG_RESET_OK: str = "Settings reset to factory defaults"
    MSG_DETECTOR_NOT_PREPARED: str = "The speech detector could not be loaded"
    MSG_NODE_PARAMS_NOT_APPLIED: str = "Node settings could not be applied on the DSP worker"
    MSG_SAVED_PARAMS_REJECTED: str = (
        "Saved node parameters rejected (defaults kept for these keys, the rest applied)"
    )
    MSG_SAVED_CURVE_NOT_USED: str = (
        "the saved equalizer curve could not be used, so the equalizer starts flat"
    )
    MSG_RUNTIME_NOT_APPLIED: str = (
        "Settings were saved but could not be applied to the live audio runtime; retry the request"
    )
    MSG_NOT_PUT_BACK: str = (
        "the audio could not go back to the saved settings either; restart the app"
    )
    # Bound for the whole-document node apply (clear + reset + batch of every node) handed to the
    # DSP worker. Worst caller wait is this plus CLAIMED_GRACE_S (2.0 s).
    NODE_APPLY_TIMEOUT_S: float = 2.0
    MSG_AUDITION_NOT_APPLIED: str = "Audition selection could not be applied on the DSP worker"
    MSG_FLUSHED: str = "Settings flushed to storage"
    MSG_SHUTDOWN_OK: str = "Pipeline state store shut down cleanly"
    MSG_RUNTIME_HYDRATED: str = "Audio runtime hydrated from saved settings"
    MSG_SAVED_MIC_MISSING_PREFIX: str = "Saved microphone was not found"
    MSG_SAVED_MIC_FALLBACK_SUFFIX: str = "falling back to default input"
    MSG_SAVED_MIC_AWAITED_SUFFIX: str = "the app waits until it is plugged in again"
    MSG_DEVICE_SCAN_FAILED: str = "The audio devices could not be listed"
    MSG_DEVICE_LOOKUP_FAILED: str = "The saved microphone could not be looked up"
    MSG_NODE_NOT_RESET: str = "the node could not be reset"
    MSG_NODE_NOT_SWITCHED: str = "on/off or the mode could not be set"
    MSG_SAVED_GRAPH_REJECTED_PREFIX: str = "Saved graph rejected"
    MSG_SAVED_GRAPH_RESTORED_SUFFIX: str = "restored default linear chain"
    MSG_SOLO_NOT_RESET: str = "The copies of the nodes for the monitor could not be reset"
    MSG_SPEAKER_CAPTURE: str = "The echo canceller runs without the sound of the speakers"
    MSG_WIRING_NOT_APPLIED: str = "The wiring could not be applied on the DSP worker"
    MSG_OUTPUTS_NOT_SET_UP: str = "The output devices could not be set up again"
    MSG_MONITOR_NOT_MOVED: str = "The monitor could not be moved to another output"
    MSG_MONITOR_NAME_STR: str = "Field 'monitor_device_name' must be a string"
    MSG_MIC_NOT_FOUND: str = "Microphone '{mic}' was not found"
    MSG_MODE_REFUSED: str = "{} refused the app mode, so it was not changed"
    MSG_NODES_NOT_REVERTED: str = "These nodes could not be put back: {}"
    MSG_ENGINE_NOT_REVERTED: str = "The former audio settings could not be restored: {}"
    MSG_ENGINE_RECONF_WARN_PREFIX: str = "Engine reconfigure warning"

