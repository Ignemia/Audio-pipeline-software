"""Canonical dictionary keys for hardware device discovery payloads."""


class DeviceJsonKeys:
    """Canonical dictionary keys for hardware device discovery payloads."""

    INDEX: str = "index"
    NAME: str = "name"
    HOST_API: str = "host_api"
    HOST_API_RAW: str = "hostapi"
    DIRECTION: str = "direction"
    MAX_INPUT_CHANNELS: str = "max_input_channels"
    MAX_OUTPUT_CHANNELS: str = "max_output_channels"
    DEFAULT_SAMPLERATE: str = "default_samplerate"
    SUPPORTED_RATES: str = "rates"
    IS_DEFAULT: str = "is_default"
    INPUTS: str = "inputs"
    OUTPUTS: str = "outputs"
    DEFAULT_INPUT_INDEX: str = "default_input_index"
    DEFAULT_OUTPUT_INDEX: str = "default_output_index"
    HOST_DEFAULT_INPUT_DEVICE: str = "default_input_device"
    HOST_DEFAULT_OUTPUT_DEVICE: str = "default_output_device"
