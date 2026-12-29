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
    MSG_STARTED: str = "The audio runs"
    MSG_ACTION_FAILED: str = "Audio engine: {action} failed"
    MSG_LOOPBACK_TARGET_FAILED: str = "The sound of the speakers cannot be used for echo removal"
    MSG_MONITORING_FAILED: str = "Listening to yourself could not be switched"
    MSG_STREAM_START_FAILED: str = (
        "The audio did not start. Another app may be using the microphone: close it"
    )
    MSG_START_FAILED: str = "The audio could not be started"
    MSG_STOP_FAILED: str = "The audio could not be stopped"
    MSG_RECONFIGURE_FAILED: str = "The audio settings could not be changed"
    MSG_ALREADY_RUNNING: str = "The audio runs already"
    MSG_STOPPED: str = "The audio is stopped"
    MSG_NOT_PREPARED: str = (
        "The audio path could not be prepared for {input_rate} Hz in and {rate} Hz: {reason}"
    )
    MSG_PREPARE_FAILED: str = "The audio could not be prepared for this microphone"
    MSG_WORKER_NOT_ATTACHED: str = "The audio worker could not take over the filters"
    MSG_INPUT_NOT_CLOSED: str = "The microphone could not be closed cleanly"
    MSG_INPUT_NOT_STARTED: str = "the microphone could not be started; is another app using it?"
    MSG_WORKER_STUCK: str = "The audio has not stopped yet. Wait a moment, then try again"
    MSG_RECONFIGURED: str = "The audio settings were changed"
    MSG_STAGED: str = "The new audio settings are used when the audio starts"
    MSG_ROLLBACK: str = "The new audio settings did not work, so the former ones are used again"
    MSG_ROLLBACK_FAILED: str = (
        "The new audio settings did not work, and the former microphone did not start either; "
        "the app keeps trying to open it"
    )
    MSG_WAITING_FOR_INPUT: str = "Waiting for the microphone to come back"
    MSG_FOUND_NOT_OPENED: str = (
        "The microphone could not be opened; the app keeps waiting for the lost one"
    )
    MSG_LOOPBACK_ARMED: str = (
        "The sound of the speakers is used for echo removal when the audio starts"
    )
    MSG_LOOPBACK_OFF: str = "The sound of the speakers is not used"
    MSG_MONITORING_UPDATED: str = "Listening to yourself was switched"
    MSG_CONFIG_VALID: str = "AudioEngineConfig valid"
    MSG_SAMPLE_RATE_BOUNDS: str = "The app cannot work with {sample_rate} Hz"
    MSG_INPUT_RATE_BOUNDS: str = (
        "The app cannot use a microphone with {sample_rate} Hz. Choose another format for it in "
        "the sound settings of Windows"
    )
    MSG_INPUT_OPENED: str = "Input stream opened"
    MSG_INPUT_OPEN_FAILED: str = (
        "The microphone could not be opened. Check that it is plugged in, that no other app uses "
        "it, and that Windows lets apps use the microphone"
    )
    MSG_RATE_MISMATCH: str = (
        "The microphone runs at {negotiated} Hz, but the app expected {requested} Hz. Refresh "
        "the device list, or choose {requested} Hz for it in the sound settings of Windows"
    )
    MSG_SOUNDDEVICE_IMPORT_FAILED: str = "Failed to import sounddevice: {error}"

