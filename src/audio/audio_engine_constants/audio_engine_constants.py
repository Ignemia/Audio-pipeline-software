"""Thread timing, channel count, and diagnostic message constants."""

from src.dsp_math import InputSampleType


class AudioEngineConstants:
    """Thread timing, channel count, and diagnostic message constants."""

    CHANNEL_COUNT: int = 1
    FALLBACK_STEREO_CHANNELS: int = 2
    FALLBACK_AUTO_BLOCKSIZE: int = 0
    INPUT_RATE_OF_THE_ENGINE: int = 0  # no microphone rate named: it is the DSP rate
    FLOAT32_DTYPE: str = InputSampleType.FLOAT32.value  # the format the sound card delivers
    CAPTURE_RESERVE_MS: float = 40.0  # room for late callbacks, about as long as the output lasts
    CAPTURE_JOIN_MS: float = 5.0  # how long a step in the voice takes to fade after lost sound
    PORT_AUDIO_ALREADY_STOPPED: int = -9983  # paStreamIsStopped
    WORKER_IDLE_SLEEP_S: float = 0.0005
    STOP_JOIN_TIMEOUT_S: float = 2.0
    WORKER_THREAD_NAME: str = "SimplyVoiceDspWorkerThread"
    KEY_DEGRADED: str = "degraded"
    KEY_CONSECUTIVE: str = "consecutive_errors"
    KEY_BYPASSED_NODES: str = "bypassed_nodes"
    KEY_FAILING_NODES: str = "failing_nodes"
    KEY_FAULTED_NODES: str = "faulted_nodes"
    KEY_MICROPHONE: str = "microphone"  # not a ring: what the sound system lost itself
    KEY_INPUT_RING: str = "input_ring"
    KEY_BROWSER_RING: str = "browser_monitor_ring"
    MSG_STARTED: str = "Real-time audio engine started"
    MSG_ACTION_FAILED: str = "Audio engine: {action} failed"
    MSG_LOOPBACK_TARGET_FAILED: str = "Set loopback target failed: {error}"
    MSG_MONITORING_FAILED: str = "Toggle monitoring failed: {error}"
    MSG_STREAM_START_FAILED: str = "Audio stream start failed: {error}"
    MSG_START_FAILED: str = "Audio engine start failed: {error}"
    MSG_STOP_FAILED: str = "Audio engine stop failed: {error}"
    MSG_RECONFIGURE_FAILED: str = "Reconfigure failed: {error}"
    MSG_ALREADY_RUNNING: str = "Audio engine is already running"
    MSG_STOPPED: str = "Real-time audio engine stopped"
    MSG_NOT_PREPARED: str = (
        "The audio path could not be prepared for {input_rate} Hz in and {rate} Hz: {reason}"
    )
    MSG_WORKER_NOT_ATTACHED: str = "The audio worker could not take over the filters"
    MSG_INPUT_NOT_CLOSED: str = "The microphone could not be closed cleanly"
    MSG_INPUT_NOT_STARTED: str = "the microphone could not be started; is another app using it?"
    MSG_WORKER_STUCK: str = "The DSP worker has not exited yet; try again in a moment"
    MSG_RECONFIGURED: str = "Audio engine reconfigured cleanly"
    MSG_STAGED: str = "Audio engine config staged while stopped"
    MSG_ROLLBACK: str = "Audio engine reconfiguration failed; rolled back to previous config"
    MSG_ROLLBACK_FAILED: str = (
        "Audio engine reconfiguration failed and the previous microphone did not start either; "
        "the app keeps trying to reopen it"
    )
    MSG_WAITING_FOR_INPUT: str = "Waiting for the microphone to come back"
    MSG_FOUND_NOT_OPENED: str = (
        "The microphone could not be opened; the app keeps waiting for the lost one"
    )
    MSG_LOOPBACK_ARMED: str = "Speaker loopback target armed for next engine start"
    MSG_LOOPBACK_OFF: str = "Speaker loopback is off"
    MSG_MONITORING_UPDATED: str = "Browser monitoring state updated"
    MSG_CONFIG_VALID: str = "AudioEngineConfig valid"
    MSG_SAMPLE_RATE_BOUNDS: str = "Internal sample rate {sample_rate} Hz out of bounds"
    MSG_INPUT_RATE_BOUNDS: str = "Input sample rate {sample_rate} Hz out of bounds"
    MSG_INPUT_OPENED: str = "Input stream opened"
    MSG_INPUT_OPEN_FAILED: str = "Failed to open hardware input stream: {error}"
    MSG_RATE_MISMATCH: str = (
        "Hardware sample-rate mismatch: requested {requested} Hz, negotiated {negotiated} Hz "
        "on device index {device_index}. "
        "Set the Windows audio format to match the engine configuration."
    )
    MSG_SOUNDDEVICE_IMPORT_FAILED: str = "Failed to import sounddevice: {error}"

