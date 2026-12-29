"""Settings keys of the AI denoise node."""


class DenoiseParamKeys:
    """Parameter names shared by settings, API and GUI."""

    MODEL: str = "model"
    LIMIT: str = "limit"
    PRESET: str = "preset"
    FAIL_POLICY: str = "failPolicy"
    STABILITY_MS: str = "stabilityMs"
    DEVICE: str = "device"
    GPU_PRIORITY: str = "gpuPriority"

    MACRO_KEYS: tuple[str, ...] = (PRESET,)  # it chooses the limit
