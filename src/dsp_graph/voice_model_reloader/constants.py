"""Answers of VoiceModelReloader to the user."""

MSG_LOADED: str = "Detector model loaded"
MSG_UNUSED: str = "Model downloaded; no speech gate uses it yet (choose it as Detector Backend)"
MSG_FALLBACK: str = (
    "The model file is installed, but the speech gate still runs a fallback detector "
    "(is onnxruntime installed?)"
)
MSG_RELOAD_FAILED: str = "Detector reload failed: {reason}"
