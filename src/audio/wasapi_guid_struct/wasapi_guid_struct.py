"""Windows GUID C-struct compatible with ole32 and mmdevapi."""

import ctypes
import uuid


class WasapiGuidStruct(ctypes.Structure):
    """Windows GUID C-struct compatible with ole32 and mmdevapi."""

    _fields_ = [
        ("Data1", ctypes.c_uint32),
        ("Data2", ctypes.c_uint16),
        ("Data3", ctypes.c_uint16),
        ("Data4", ctypes.c_ubyte * 8),
    ]

    @staticmethod
    def s_FromUuidStr(guid_str: str) -> "WasapiGuidStruct":
        """Parse string GUID into little-endian Windows GUID structure."""
        try:
            parsed = uuid.UUID(guid_str)
            raw = parsed.bytes_le
            inst = WasapiGuidStruct()
            ctypes.memmove(ctypes.byref(inst), raw, 16)
            return inst
        except Exception as exc:
            raise ValueError(f"Invalid GUID '{guid_str}': {exc}") from exc
        finally:
            pass

    def m_to_uuid_str(self) -> str:
        """Convert C struct back to lowercase canonical UUID string."""
        try:
            raw = ctypes.string_at(ctypes.byref(self), 16)
            return str(uuid.UUID(bytes_le=raw)).lower()
        except Exception:
            return ""
        finally:
            pass

