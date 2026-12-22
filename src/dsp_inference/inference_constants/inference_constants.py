"""Constants of the inference library: model pins, locations, messages and DXGI ids."""


class InferenceConstants:
    """Single home of the pinned model facts and the loader messages."""

    ONNX_MODULE: str = "onnxruntime"
    DML_PROVIDER: str = "DmlExecutionProvider"
    CPU_PROVIDER: str = "CPUExecutionProvider"
    MODEL_DIR_REL: str = "assets/models"
    REPO_MARKER_FILE: str = "pyproject.toml"
    HASH_CHUNK_BYTES: int = 1 << 16

    MSG_MODEL_MISSING: str = "Model file not found (download it first)"
    MSG_MODEL_HASH: str = "Model file SHA-256 does not match the pinned hash"
    MSG_MODEL_OK: str = "Model verified"
    MSG_ONNX_MISSING: str = "onnxruntime is not installed"
    MSG_ONNX_LOADED: str = "ONNX session loaded"
    MSG_DML_MISSING: str = "This onnxruntime build has no DirectML provider"
    MSG_DML_INACTIVE: str = "DirectML did not take the session (it would run on the CPU)"
    MSG_UNKNOWN_MODEL: str = "Model id not found"

    ID_SILERO: str = "silero"
    ID_DPDFNET8: str = "dpdfnet8"
    ID_DPDFNET2: str = "dpdfnet2"

    SILERO_FILE_NAME: str = "silero_vad.onnx"
    SILERO_SHA256: str = "F6F4407B41E05E277E7F5CFD9B9AE957B1DFE763C6076A934734C0B448E09B31"
    SILERO_SIZE_BYTES: int = 2204103
    SILERO_UPSTREAM_COMMIT: str = "446da2ad95fc90d67a3b12e12ea3f5410b9b3ec4"
    SILERO_UPSTREAM_URL: str = (
        "https://raw.githubusercontent.com/snakers4/silero-vad/"
        "446da2ad95fc90d67a3b12e12ea3f5410b9b3ec4/src/silero_vad/data/silero_vad.onnx"
    )

    DPDFNET_REVISION: str = "dd6818d00f50c836fed43a6243ebe49116de5964"
    DPDFNET_LICENSE_URL: str = (
        "https://raw.githubusercontent.com/ceva-ip/DPDFNet/"
        "9bd9844a227bb6aa57e55588d8d0e961fcff1c46/LICENSE"
    )
    DPDFNET_URL_PREFIX: str = "https://huggingface.co/Ceva-IP/DPDFNet/resolve/"
    DPDFNET8_FILE_NAME: str = "dpdfnet8_48khz_hr.onnx"
    DPDFNET8_SHA256: str = "7B3AFBB260A08FE9AF3D16E3BDA992971BE1E7E951D1DEE7C2D235F5C43F5631"
    DPDFNET8_SIZE_BYTES: int = 14857107
    DPDFNET2_FILE_NAME: str = "dpdfnet2_48khz_hr.onnx"
    DPDFNET2_SHA256: str = "7F0575A5CEC0BA4FFD8F8BD657E06D007E4CCDD955D76FAAB922B9D3291DC14B"
    DPDFNET2_SIZE_BYTES: int = 10493337

    HOP_SAMPLES: int = 480
    SAMPLE_RATE: int = 48000
    MSG_CHANNEL_UNSUPPORTED: str = "The hop channel needs Windows"
    MSG_CHANNEL_FAILED: str = "The hop channel could not be opened"

    INWORLD_RUNTIME_DIR: str = ".venv-inworld"
    INWORLD_STAMP_FILE: str = "resonant-inworld.json"
    INWORLD_LOG_FILE: str = "inworld-child.log"
    INWORLD_INSTALL_COMMAND: str = "run.ps1 install-inworld"
    INWORLD_COMMIT: str = "2c7fa05d72bc006e2dfa98ccc347dbb2e97286c9"
    INWORLD_PACKAGE_URL: str = (
        "https://github.com/inworld-ai/voice-isolator/archive/"
        "2c7fa05d72bc006e2dfa98ccc347dbb2e97286c9.zip"
    )
    INWORLD_TORCH: str = "2.11.0+cu128"
    INWORLD_TORCH_INDEX: str = "https://download.pytorch.org/whl/cu128"
    INWORLD_TRITON_WINDOWS: str = "3.9.0.post30"
    INWORLD_REPO_ID: str = "inworld/voice-isolator"
    INWORLD_WEIGHTS_FILE: str = "denoiser_realtime.safetensors"
    INWORLD_WEIGHTS_REVISION: str = "9b0285b3fe8403aa8e2f1dbb2165a80a4294c970"
    INWORLD_WEIGHTS_SHA256: str = "76598F05523C0669E76562A8B2F31C9D395FCA316E80C907EE11775E7497AE0F"
    INWORLD_LOOKAHEAD_FRAMES: int = 2
    INWORLD_WINDOW_FRAMES: int = 400
    INWORLD_BLOCK_HOPS: int = 2
    INWORLD_BLOCK_SAMPLES: int = 960
    INWORLD_WARMUP_BLOCKS: int = 150
    INWORLD_WARMUP_SKIP: int = 50
    INWORLD_SLOW_P99_MS: float = 12.0
    INWORLD_START_TIMEOUT_S: float = 120.0
    INWORLD_BLOCK_TIMEOUT_MS: float = 18.0
    INWORLD_REQUIRED_FREE_BYTES: int = 10 * 1024 * 1024 * 1024
    MSG_INWORLD_NOT_INSTALLED: str = "Not installed"
    MSG_INWORLD_BROKEN: str = "The installation is incomplete; install it again"
    MSG_INWORLD_OUTDATED: str = "The installed version is out of date; install it again"
    MSG_INWORLD_NO_CUDA: str = "No NVIDIA graphics card is available to Inworld"
    MSG_INWORLD_SLOW: str = "Inworld is ready, but this graphics card is slow right now"
    MSG_INWORLD_NOT_FINITE: str = "Inworld produced invalid audio"
    MSG_INWORLD_START_FAILED: str = "Inworld did not start"
    MSG_INWORLD_READY: str = "Inworld is ready"

    MSG_PRIORITY_REFUSED: str = "Windows did not allow this, so your game goes first."

    PCI_VENDOR_NVIDIA: int = 0x10DE
    PCI_VENDOR_AMD: int = 0x1002
    PCI_VENDOR_INTEL: int = 0x8086
    PCI_VENDOR_MICROSOFT: int = 0x1414
    DXGI_FLAG_SOFTWARE: int = 2
    DXGI_IID_FACTORY1: str = "770aae78-f26f-4dba-a829-253c83d1b387"
    DXGI_MAX_ADAPTERS: int = 16
    BYTES_PER_MB: int = 1024 * 1024
