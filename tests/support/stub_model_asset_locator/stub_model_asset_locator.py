"""Model locator that pretends some models are installed."""

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_inference import ModelAssetLocator, ModelAssetSpec


class StubModelAssetLocator(ModelAssetLocator):
    """No files are read."""

    def __init__(self, installed: tuple[str, ...]) -> None:
        """Keep the installed ids."""
        try:
            super().__init__()
            self.m_installed: tuple[str, ...] = installed
        except Exception:
            raise
        finally:
            pass

    def m_resolve(self, spec: ModelAssetSpec, override: str = "") -> ServiceResult[str]:
        """Return a path only for an installed id."""
        try:
            if spec.m_model_id in self.m_installed:
                return ServiceResult.s_Ok(override or spec.m_file_name, "")
            return ServiceResult.s_Err("missing", StatusCode.ERROR, "")
        except Exception:
            raise
        finally:
            pass
