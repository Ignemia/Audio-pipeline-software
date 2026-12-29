"""Geometry, file names and ONNX I/O contract of the ResonantVAD-CNN."""

from src.dsp_math import MelFilterbank


class ResonantCnnConstants:
    """The streaming ONNX contract shared by the runtime runner and tools/vad_training."""

    MODEL_FILE_NAME: str = "resonant_vad_cnn.onnx"
    SAMPLE_RATE: int = MelFilterbank.DEFAULT_SAMPLE_RATE
    HOP_SAMPLES: int = 320
    FRAME_SAMPLES: int = MelFilterbank.DEFAULT_N_FFT
    N_MELS: int = MelFilterbank.DEFAULT_N_MELS
    INPUT_FEATURES: str = "features"
    INPUT_STATE: str = "state_in"
    OUTPUT_PROBS: str = "probs"
    OUTPUT_STATE: str = "state_out"
    PARAMETER_BUDGET: int = 100_000
    PARITY_TOLERANCE: float = 1e-4
    MSG_MODEL_MISSING: str = "ResonantVAD-CNN model file not found"
    MSG_ONNX_IO: str = "ResonantVAD-CNN ONNX inputs/outputs do not match the streaming contract"
    MSG_LOAD_FAILED: str = "ResonantVAD-CNN load failed"
    MSG_MODEL_OK: str = "ResonantVAD-CNN model loaded"
