"""Description of one downloadable, pinned model file."""


class ModelAssetSpec:
    """Read-only facts about a model: where it comes from, its hash and its licence."""

    def __init__(
        self,
        model_id: str,
        title: str,
        file_name: str,
        url: str,
        sha256: str,
        size_bytes: int,
        license_id: str,
        license_url: str,
        commercial_ok: bool,
    ) -> None:
        """Store the pin."""
        try:
            self.__m_model_id: str = model_id
            self.__m_title: str = title
            self.__m_file_name: str = file_name
            self.__m_url: str = url
            self.__m_sha256: str = sha256.upper()
            self.__m_size_bytes: int = size_bytes
            self.__m_license_id: str = license_id
            self.__m_license_url: str = license_url
            self.__m_commercial_ok: bool = commercial_ok
        except Exception as exc:
            raise RuntimeError("Failed to initialize ModelAssetSpec") from exc
        finally:
            pass

    @property
    def m_model_id(self) -> str:
        """Short id used by settings and the API."""
        try:
            return self.__m_model_id
        except Exception:
            return ""
        finally:
            pass

    @property
    def m_title(self) -> str:
        """Human name."""
        try:
            return self.__m_title
        except Exception:
            return ""
        finally:
            pass

    @property
    def m_file_name(self) -> str:
        """File name under assets/models."""
        try:
            return self.__m_file_name
        except Exception:
            return ""
        finally:
            pass

    @property
    def m_url(self) -> str:
        """Pinned download URL."""
        try:
            return self.__m_url
        except Exception:
            return ""
        finally:
            pass

    @property
    def m_sha256(self) -> str:
        """Upper-case SHA-256 of the file."""
        try:
            return self.__m_sha256
        except Exception:
            return ""
        finally:
            pass

    @property
    def m_size_bytes(self) -> int:
        """Download size, shown before the user starts it."""
        try:
            return self.__m_size_bytes
        except Exception:
            return 0
        finally:
            pass

    @property
    def m_license_id(self) -> str:
        """SPDX licence id."""
        try:
            return self.__m_license_id
        except Exception:
            return ""
        finally:
            pass

    @property
    def m_license_url(self) -> str:
        """Licence text saved next to the model."""
        try:
            return self.__m_license_url
        except Exception:
            return ""
        finally:
            pass

    @property
    def m_commercial_ok(self) -> bool:
        """False marks a model that must not move to the Rust rewrite."""
        try:
            return self.__m_commercial_ok
        except Exception:
            return False
        finally:
            pass

    def m_to_dict(self) -> dict[str, object]:
        """API form."""
        try:
            return {
                "id": self.__m_model_id,
                "title": self.__m_title,
                "file_name": self.__m_file_name,
                "download_bytes": self.__m_size_bytes,
                "license": self.__m_license_id,
                "commercial_ok": self.__m_commercial_ok,
            }
        except Exception:
            return {}
        finally:
            pass
