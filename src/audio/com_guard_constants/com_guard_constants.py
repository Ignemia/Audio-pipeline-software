"""Windows COM / OLE32 initialization flags and HRESULT constants."""


class ComGuardConstants:
    """Constants for thread-local Windows COM apartment initialization."""

    COINIT_MULTITHREADED: int = 0x0
    COINIT_APARTMENTTHREADED: int = 0x2
    S_OK_HRESULT: int = 0x0
    S_FALSE_HRESULT: int = 0x1
    RPC_E_CHANGED_MODE_HRESULT: int = -0x7FFEFFFA  # 0x80010106 signed 32-bit
    OLE32_DLL_NAME: str = "ole32"
    PLATFORM_WIN32: str = "win32"
