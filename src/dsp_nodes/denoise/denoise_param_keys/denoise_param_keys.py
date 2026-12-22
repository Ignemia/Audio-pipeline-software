"""Settings keys of the AI denoise node."""


class DenoiseParamKeys:
    """Parameter names shared by settings, API and GUI."""

    MODEL: str = "model"
    LIMIT: str = "limit"
    PRESET: str = "preset"
    FAIL_POLICY: str = "failPolicy"
    STABILITY_MS: str = "stabilityMs"
    ADAPTER: str = "adapter"
    GPU_PRIORITY: str = "gpuPriority"
