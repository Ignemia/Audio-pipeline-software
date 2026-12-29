"""CLI argument flags, help strings, and launcher diagnostic constants."""

from src.api import HttpServerConstants
from src.config import EnvironmentConstants


class LauncherConstants:
    """CLI argument flags, help strings, and launcher diagnostic constants."""

    FLAG_HELP: str = "--help"
    HELP_HELP: str = "Show this help message and exit"
    FLAG_HTTP_WEB: str = "-w"
    FLAG_HTTP_SHORT: str = "-h"
    FLAG_HTTP: str = "--http"
    DEST_HTTP: str = "http"
    HELP_HTTP: str = f"Port of the web page and API (default: {HttpServerConstants.DEFAULT_PORT})"
    FLAG_HTTP_HOST_SHORT: str = "-hh"
    FLAG_HTTP_HOST: str = "--http-host"
    DEST_HTTP_HOST: str = "http_host"
    HELP_HTTP_HOST: str = (
        f"Host network interface for HTTP Server (default: {HttpServerConstants.DEFAULT_HOST}). "
        "Any other address lets everyone in that network listen to the microphone, load "
        "recordings and change settings"
    )
    FLAG_HEADLESS_SHORT: str = "-hl"
    FLAG_HEADLESS: str = "--headless"
    FLAG_NO_GUI: str = "--no-gui"
    DEST_NO_GUI: str = "no_gui"
    HELP_NO_GUI: str = "No effect any more; still accepted for existing start scripts"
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
        "Launch isolated testing environment with its own settings and recordings"
    )
    COMPARE_PAGE_HASH: str = "#compare"  # the webapp's address of the Compare page
    MSG_SETTINGS_LOAD_ERR: str = "Your settings could not be loaded"
    MSG_SETTINGS_NOT_REPAIRED: str = "The repaired settings could not be saved"
    MSG_SETTINGS_STORAGE: str = "Settings storage"
    MSG_ENV_MODE: str = "Environment mode"
    MSG_ENGINE_START_ERR: str = "Your voice is not sent yet"
    MSG_OPEN_WORKSTATION: str = "Open Workstation"
    MSG_COMPARE_RECORDINGS: str = "Compare recordings"
    MSG_STARTED: str = "The app has started"
    MSG_START_ENDED: str = "The start was ended by a signal"
    MSG_INNER_ERROR: str = "something went wrong inside the app; the log has the details"
    MSG_STOPPED: str = "The app has stopped"
    MSG_STOP_ERR: str = "The app did not stop cleanly"
    MSG_SIGNAL: str = "The app was told to stop (signal {signum}) and is closing"
    MSG_STARTUP_ERR: str = "The app could not start"
    MSG_PART_NOT_STARTED: str = "Did not start: {part}"
    MSG_PART_NOT_STOPPED: str = "Did not stop cleanly: {part} ({reason})"
    MSG_STILL_RUNNING: str = "it still runs"
    MSG_NODE_LEFT_OUT: str = "The filter '{name}' could not be built, so the sound runs without it"
    MSG_CHAIN_FAILED: str = "The filters could not be connected, so no sound would reach the output"
    MSG_CHAIN_OPEN: str = "no way from the microphone to the output"
    MSG_PORT_RANGE: str = (
        f"HTTP port {{port}} is outside {HttpServerConstants.MIN_PORT} to "
        f"{HttpServerConstants.MAX_PORT}"
    )
    MSG_API_ROUTES_ERR: str = "The control API routes could not be registered"
    PART_API_ROUTES: str = "the control API routes"
    PART_DEBUG_PROBES: str = "the debug probes and their routes"
    PART_DENOISE_SUPERVISOR: str = "the restart after a model change"
    PART_DENOISE_STATUS: str = "the figures of the noise removal"
    PART_DIAGNOSTICS: str = "the runtime log and probes"
    PART_DEVICE_SCAN: str = "the audio device scan"
    PART_OUTPUT_ROUTING: str = "the saved output routing"
    PART_OUTPUT_RECONNECT: str = "the reconnect of lost outputs"
    PART_INPUT_RECONNECT: str = "the reconnect of a lost microphone"
    PART_STOP_SIGNALS: str = "the clean stop with Ctrl+C"
    PART_HTTP_SERVER: str = "the HTTP server"
    PART_DOWNLOADS: str = "the model download"
    PART_HARDWARE_REPORT: str = "the report about the parts of this computer"
    PART_RECORDING: str = "the recording"
    PART_ENGINE: str = "the audio engine"
    PART_OUTPUTS: str = "the sound outputs"
    PART_SETTINGS_SAVING: str = "the saving of the settings"
    PART_LOG_SYNC: str = "the writing of the runtime log"
    PART_LOAD_PROBE: str = "the process load probe"
    PART_ENGINE_PROBE: str = "the engine status probe"
    PART_CAPTURE_WRITER: str = "the writer of audio captures"
    PART_CAPTURE_TAP: str = "the audio tap of the captures"
    PART_TRACE_RECORDER: str = "the telemetry trace"
    MSG_NOT_INSTALLED: str = "not installed"
    MSG_TELEMETRY_WORK: str = (
        "  - adds work to the audio path while a capture is armed (copies tapped nodes)"
    )
    MSG_TELEMETRY_DISK: str = (
        "  - writes your voice and room audio UNENCRYPTED to disk, up to {limit_mb} MB; with the "
        "logs and traces of the last {runs} runs up to {total_mb} MB"
    )
    MSG_TELEMETRY_DIR: str = "  - output directory: {root}"
    MSG_TELEMETRY_SCOPE: str = (
        "  - development machines only; never use during a live broadcast or call"
    )
    MSG_NETWORK_HOSTS: str = (
        "Open to the network: everyone in it can listen to the microphone, load recordings and "
        "change settings. The live telemetry stream and /api/debug check the Host name ({hosts}; "
        + FLAG_HTTP_HOST
        + " <ip> allows one more), which keeps nobody out. Any web page opened in a browser there "
        "can also make it play the live audio."
    )
    MSG_DEV_LOG: str = "Runtime log (--dev, every severity): {logs_dir}"
    MAIN_LOOP_WAIT_S: float = 0.1
