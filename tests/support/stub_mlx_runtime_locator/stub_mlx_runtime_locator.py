"""MLX locator whose files are always fine."""

from src.dsp_core import ServiceResult
from src.dsp_inference import MlxRuntimeLocator


class StubMlxRuntimeLocator(MlxRuntimeLocator):
    """No files are read."""

    def m_check_files(self) -> ServiceResult[bool]:
        """Skip the hashes."""
        try:
            return ServiceResult.s_Ok(True, "")
        except Exception:
            raise
        finally:
            pass
