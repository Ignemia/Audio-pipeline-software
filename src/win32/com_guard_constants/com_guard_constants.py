"""Windows COM / OLE32 initialization flags and HRESULT constants."""


class ComGuardConstants:
    """Constants for thread-local Windows COM apartment initialization."""

    COINIT_MULTITHREADED: int = 0x0
    S_OK_HRESULT: int = 0x0
    S_FALSE_HRESULT: int = 0x1
    RPC_E_CHANGED_MODE_HRESULT: int = -0x7FFEFEFA  # 0x80010106 signed 32-bit
    HRESULT_MASK: int = 0xFFFFFFFF
    LOG_COMPONENT: str = "win32"
    MSG_INIT_FAILED: str = "COM could not be initialized on this thread"
