"""Constants of the inference library: model pins, locations, messages and DXGI ids."""


from src.dsp_core import DspBaseConstants


class InferenceConstants:
    """Single home of the pinned model facts and the loader messages."""

    ONNX_MODULE: str = "onnxruntime"
    DML_PROVIDER: str = "DmlExecutionProvider"
    CPU_PROVIDER: str = "CPUExecutionProvider"
    MODEL_DIR_REL: str = "assets/models"

    MSG_MODEL_MISSING: str = "Model file not found (download it first)"
    MSG_MODEL_HASH: str = "Model file SHA-256 does not match the pinned hash"
    MSG_MODEL_OK: str = "Model verified"
    MSG_ONNX_MISSING: str = "onnxruntime is not installed"
    MSG_ONNX_LOADED: str = "ONNX session loaded"
    MSG_DML_MISSING: str = "This onnxruntime build has no DirectML provider"
    MSG_DML_INACTIVE: str = "DirectML did not take the session (it would run on the CPU)"
    MSG_UNKNOWN_MODEL: str = "Model id not found"
    MSG_MODEL_FETCH_FAILED: str = "Model fetch failed"
    MSG_MODEL_RESOLVE_FAILED: str = "Model resolve failed"
    MSG_ONNX_LOAD_FAILED: str = "ONNX load failed"
    MSG_ONNX_NOT_LOADED: str = "ONNX session not loaded"
    MSG_ONNX_INFERENCE_FAILED: str = "ONNX inference failed"
    MSG_NPU_LOAD_FAILED: str = "NPU load failed"
    MSG_NOT_REMOVING: str = "Not removing"  # followed by the folder that is not ours

    MSG_ADAPTERS_FAILED: str = "The graphics cards could not be read"
    MSG_NPU_LOOKUP_FAILED: str = "The list of NPUs could not be read"
    MSG_DEVICES_FAILED: str = "The devices of this computer could not be listed"

    KEY_CARD_PREFIX: str = "gpu-"
    NAME_PROCESSOR: str = "Processor"
    NAME_APPLE: str = "Mac graphics"
    CUDA_INDEX_UNKNOWN: int = -1  # NVIDIA's number is unknown: it chooses the card
    SEPARATE_CARD_MB: int = 3072  # built-in graphics report less memory of their own
    WORK_CARD_NAMES: tuple[str, ...] = (
        "Quadro",
        "NVIDIA RTX",
        "NVIDIA T1",
        "NVIDIA T2",
        "NVIDIA T4",
        "NVIDIA T5",
        "NVIDIA T6",
        "Radeon Pro",
        "Arc Pro",
        "FirePro",
    )

    NPU_CLASS_KEY: str = (
        r"SYSTEM\CurrentControlSet\Control\Class\{f01a9d53-3ff6-48d2-9f97-c8a7004be10c}"
    )
    NPU_INTEL_MARKER: str = "VEN_8086"
    NPU_TOO_OLD: tuple[str, ...] = ("DEV_7D1D",)  # Core Ultra 100; Windows ML asks for the 200s
    NPU_CACHE_DIR: str = "npu-cache"
    NO_CPU_FALLBACK_KEY: str = "session.disable_cpu_ep_fallback"
    OPENVINO_PROVIDER: str = "OpenVINOExecutionProvider"
    WINML_MODULE: str = "winui3.microsoft.windows.ai.machinelearning"
    WINML_BOOTSTRAP_MODULE: str = (
        "winui3.microsoft.windows.applicationmodel.dynamicdependency.bootstrap"
    )
    NPU_INSTALL_COMMAND: str = "run.ps1 install-npu"
    NPU_PACKAGE: str = "onnxruntime-windowsml"  # takes the place of the packages below
    NPU_REPLACED_PACKAGES: tuple[str, ...] = ("onnxruntime-directml", "onnxruntime")
    # The Windows App Runtime and its Python bindings (requirements-npu.txt) belong together:
    # change both pins at once.
    NPU_RUNTIME_ID: str = "Microsoft.WindowsAppRuntime.2"
    NPU_RUNTIME_VERSION: str = "2.3.1"
    NPU_BINDINGS_VERSION: str = "2.3.0"
    NPU_TERMS_URL: str = (
        "https://learn.microsoft.com/windows/ai/new-windows-ml/supported-execution-providers"
    )
    MSG_NPU_MISSING: str = "Windows found no usable NPU"
    MSG_WINML_MISSING: str = "NPU support is not installed"
    MSG_WINML_UNSUPPORTED: str = "Windows offers no NPU support for this computer"
    MSG_WINML_NOT_DOWNLOADED: str = "Intel's NPU part has not been downloaded"
    MSG_WINML_FAILED: str = "Windows could not install Intel's NPU part"
    MSG_WINML_READY: str = "NPU support is ready"



    LICENSE_APACHE: str = "Apache-2.0"
    LICENSE_MIT: str = "MIT"
    MODEL_RATE_LABEL: str = "(48 kHz)"

    SILERO_NAME: str = "Silero VAD"
    SILERO_FILE_NAME: str = "silero_vad.onnx"
    SILERO_SHA256: str = "F6F4407B41E05E277E7F5CFD9B9AE957B1DFE763C6076A934734C0B448E09B31"
    SILERO_SIZE_BYTES: int = 2204103
    SILERO_UPSTREAM_COMMIT: str = "446da2ad95fc90d67a3b12e12ea3f5410b9b3ec4"
    SILERO_UPSTREAM_URL: str = (
        "https://raw.githubusercontent.com/snakers4/silero-vad/"
        f"{SILERO_UPSTREAM_COMMIT}/src/silero_vad/data/silero_vad.onnx"
    )
    SILERO_LICENSE_URL: str = (
        "https://raw.githubusercontent.com/snakers4/silero-vad/"
        f"{SILERO_UPSTREAM_COMMIT}/LICENSE"
    )

    DPDFNET_REVISION: str = "dd6818d00f50c836fed43a6243ebe49116de5964"
    DPDFNET_LICENSE_URL: str = (
        "https://raw.githubusercontent.com/ceva-ip/DPDFNet/"
        "9bd9844a227bb6aa57e55588d8d0e961fcff1c46/LICENSE"
    )
    DPDFNET_URL_PREFIX: str = "https://huggingface.co/Ceva-IP/DPDFNet/resolve/"
    DPDFNET8_NAME: str = "DPDFNet-8"
    DPDFNET8_FILE_NAME: str = "dpdfnet8_48khz_hr.onnx"
    DPDFNET8_SHA256: str = "7B3AFBB260A08FE9AF3D16E3BDA992971BE1E7E951D1DEE7C2D235F5C43F5631"
    DPDFNET8_SIZE_BYTES: int = 14857107
    DPDFNET2_NAME: str = "DPDFNet-2"
    DPDFNET2_FILE_NAME: str = "dpdfnet2_48khz_hr.onnx"
    DPDFNET2_SHA256: str = "7F0575A5CEC0BA4FFD8F8BD657E06D007E4CCDD955D76FAAB922B9D3291DC14B"
    DPDFNET2_SIZE_BYTES: int = 10493337

    FASTENHANCER_URL_PREFIX: str = (
        "https://github.com/aask1357/fastenhancer/releases/download/onnx-48khz-v1/"
    )
    FASTENHANCER_LICENSE_URL: str = (
        "https://raw.githubusercontent.com/aask1357/fastenhancer/"
        "85d98a689a85b956dec384f258b075859ca50263/LICENSE"
    )
    FASTENHANCER_S_NAME: str = "FastEnhancer-S"
    FASTENHANCER_S_FILE_NAME: str = "fastenhancer_s_spec.onnx"
    FASTENHANCER_S_SHA256: str = "A47A4AEA48C7BFD053EB83B6B986BBAA518AD26C4979AF3736D8EF963CEFD818"
    FASTENHANCER_S_SIZE_BYTES: int = 872039
    FASTENHANCER_M_NAME: str = "FastEnhancer-M"
    FASTENHANCER_M_FILE_NAME: str = "fastenhancer_m_spec.onnx"
    FASTENHANCER_M_SHA256: str = "12A5FE6A28BD32CA02D2838DBED3C33954C1CA35E1E6440F47121C6B79AEC859"
    FASTENHANCER_M_SIZE_BYTES: int = 2097348

    HOP_SAMPLES: int = 480
    SAMPLE_RATE: int = DspBaseConstants.DEFAULT_SAMPLE_RATE
    MSG_CHANNEL_UNSUPPORTED: str = "The hop channel needs Windows"
    MSG_CHANNEL_FAILED: str = "The hop channel could not be opened"
    CHANNEL_NAME_PREFIX: str = "ra_hop_"
    CHANNEL_REQUEST_SUFFIX: str = "_req"  # the event the parent sets for the child
    CHANNEL_REPLY_SUFFIX: str = "_rsp"  # the event the child sets for the parent

    SHORT_COMMIT_CHARS: int = 7  # the version shown for a pinned commit, as git shortens it
    INWORLD_RUNTIME_DIR: str = ".venv-inworld"
    INWORLD_STAMP_FILE: str = "resonant-inworld.json"  # name kept: marks existing installs
    INWORLD_LOG_FILE: str = "inworld-child.log"
    INWORLD_INSTALL_COMMAND: str = "run.ps1 install-inworld"
    INWORLD_HF_DIR: str = "hf"  # downloaded weights, inside the runtime folder
    HF_MODEL_FOLDER: str = "hub/models--{repo}/snapshots/{revision}"  # as huggingface_hub names it
    HF_OFFLINE_VARIABLE: str = "HF_HUB_OFFLINE"
    # huggingface_hub puts these before HF_HOME, so a user's own would move the download
    HF_CACHE_VARIABLES: tuple[str, ...] = ("HF_HUB_CACHE", "HUGGINGFACE_HUB_CACHE")
    INWORLD_TRITON_CACHE_DIR: str = "triton-cache"
    INWORLD_COMPILER_PATH: tuple[str, ...] = (  # the C compiler that comes with triton
        "Lib",
        "site-packages",
        "triton",
        "runtime",
        "tcc",
        "tcc.exe",
    )
    VENV_CONFIG_FILE: str = "pyvenv.cfg"  # marks a folder as a Python environment
    INWORLD_COMMIT: str = "2c7fa05d72bc006e2dfa98ccc347dbb2e97286c9"
    INWORLD_PACKAGE_URL: str = (
        "https://github.com/inworld-ai/voice-isolator/archive/"
        f"{INWORLD_COMMIT}.zip"
    )
    INWORLD_TORCH: str = "2.11.0+cu128"
    INWORLD_TORCH_INDEX: str = "https://download.pytorch.org/whl/cu128"
    INWORLD_TRITON_WINDOWS: str = "3.9.0.post30"
    # SHA-256 of the archive at INWORLD_PACKAGE_URL.
    INWORLD_PACKAGE_SHA256: str = "c96f4c6ee9d853fe9f07df2cbf360fb0f1609e76d43452e23be830014fd5ef2a"
    # The whole environment with versions and checksums, written from requirements-inworld.txt.
    INWORLD_LOCK_FILE: str = "requirements-inworld.lock"
    PIP_LOCK_FILE: str = "requirements-pip.lock"
    APP_LOCK_FILE: str = "requirements.lock"
    NPU_LOCK_FILE: str = "requirements-npu.lock"
    MLX_LOCK_FILE: str = "requirements-mlx.lock"
    # The pins of the first lock file, for installs whose stamp does not name theirs yet: they stay
    # valid until a pin changes. Never update it.
    INWORLD_UNRECORDED_PACKAGES: str = (
        "B8B6292BA9528C28D68616B134D5282FC6DB85AE542AEE82248AD6D8ACF1C94D"
    )
    INWORLD_LICENSE_URL_PREFIX: str = (
        "https://raw.githubusercontent.com/inworld-ai/voice-isolator/"
    )
    INWORLD_LICENSE_FILES: tuple[str, ...] = ("LICENSE", "NOTICE")
    INWORLD_REPO_ID: str = "inworld/voice-isolator"
    INWORLD_WEIGHTS_FILE: str = "denoiser_realtime.safetensors"
    INWORLD_WEIGHTS_REVISION: str = "9b0285b3fe8403aa8e2f1dbb2165a80a4294c970"
    INWORLD_WEIGHTS_SHA256: str = "76598F05523C0669E76562A8B2F31C9D395FCA316E80C907EE11775E7497AE0F"
    INWORLD_LOOKAHEAD_FRAMES: int = 2
    INWORLD_WINDOW_FRAMES: int = 400
    INWORLD_BLOCK_HOPS: int = 2
    INWORLD_BLOCK_SAMPLES: int = INWORLD_BLOCK_HOPS * HOP_SAMPLES
    INWORLD_WARMUP_BLOCKS: int = 150
    INWORLD_WARMUP_SKIP: int = 50
    INWORLD_WARMUP_NOISE_LEVEL: float = 0.02
    INWORLD_WARMUP_NOISE_SEED: int = 0
    INWORLD_START_POLL_S: float = 0.02  # how often the parent looks whether the child is warm
    INWORLD_RESET_TIMEOUT_MS: float = 100.0
    INWORLD_RESET_BLOCKS: int = 4  # the first blocks of a fresh stream take up to 23 ms
    INWORLD_SLOW_P99_MS: float = 12.0
    INWORLD_START_TIMEOUT_S: float = 120.0
    INWORLD_BLOCK_TIMEOUT_MS: float = 18.0
    INWORLD_STOP_TIMEOUT_S: float = 2.0  # wait for the child before it is killed
    INWORLD_LOG_TAIL_BYTES: int = 400  # end of the child's log shown in a start error
    INWORLD_REQUIRED_FREE_BYTES: int = 10 * 1024 * 1024 * 1024
    # Inworld for Apple chips (Apache-2.0): a port with its own program file, "bf16" build
    MLX_DIR: str = "inworld-mlx"
    MLX_BUILD: str = "bf16/"
    MLX_MODULE_NAME: str = "simply_voice_inworld_mlx"
    MLX_CODE_FILE: str = "mlx_model.py"
    MLX_INSTALL_COMMAND: str = "python tools/inworld_runtime/__init__.py install"
    MLX_URL_PREFIX: str = (
        "https://huggingface.co/moonbox-dev/voice-isolator-realtime-MLX/resolve/"
    )
    MLX_REVISION: str = "ff92fd19310e9b6ba1788f7eb972bbc63d0e4c09"
    MLX_LICENSE_FILES: tuple[str, ...] = ("LICENSE", "NOTICE")
    MLX_FILES: tuple[tuple[str, str], ...] = (
        ("config.json", "11FE29F8EEE4DDAFB7575129554B5E02A965A4AF75C46EC5C94DFC77624B247C"),
        ("mlx_model.py", "3C66BAE844DFD3F45050091DB8219CE26303DF2CBBE96C1308F33B78B3D6808C"),
        ("model.safetensors", "8F5DB061AE37239AF8122A0083DD12A35DA780C65B8C75C02F379D26A6109E99"),
    )
    MLX_WARMUP_BLOCKS: int = 320  # 6.4 s: past the point where two windows overlap

    MSG_INWORLD_NOT_INSTALLED: str = "Not installed"
    MSG_INWORLD_BROKEN: str = "The installation is incomplete; install it again"
    MSG_INWORLD_OUTDATED: str = "The installed version is out of date; install it again"
    MSG_INWORLD_NO_CUDA: str = "No NVIDIA graphics card is available to Inworld"
    MSG_INWORLD_SLOW: str = "Inworld is ready, but this graphics card is slow right now"
    MSG_INWORLD_NOT_FINITE: str = "Inworld produced invalid audio"
    LOG_COMPONENT: str = "inference"
    MSG_INWORLD_HUNG: str = "The Inworld process did not stop and is ended by force"
    MSG_INWORLD_NOT_ENDED: str = "The Inworld process could not be ended and may still run"
    MSG_INWORLD_START_FAILED: str = "Inworld did not start"
    MSG_INWORLD_STREAM_FAILED: str = "Inworld stream failed"
    MSG_INWORLD_INFERENCE_FAILED: str = "Inworld inference failed"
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
