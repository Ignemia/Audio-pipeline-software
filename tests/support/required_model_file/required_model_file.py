"""The model file a test needs: skip when it is not installed, fail when it is broken."""

from pathlib import Path

import pytest

from src.dsp_inference import (
    ModelAssetCatalog,
    ModelAssetId,
    ModelAssetLocator,
    OnnxSessionHost,
)


class RequiredModelFile:
    """Only an absent file or an absent onnxruntime is a reason to skip a model test."""

    @staticmethod
    def s_Path(model_id: ModelAssetId) -> str:
        """Return the checked path of an installed model; an unusable file fails the test."""
        try:
            spec = ModelAssetCatalog.s_Get(model_id.value).m_get_data()
            assert spec is not None, model_id
            if not OnnxSessionHost.s_IsRuntimeAvailable():
                pytest.skip("onnxruntime is not installed")
            if not Path(ModelAssetLocator.s_PathFor(spec)).is_file():
                pytest.skip(f"{spec.m_file_name} is not installed")
            found = ModelAssetLocator().m_resolve(spec)
            path = found.m_get_data()
            assert found.m_is_ok() and path, found.m_get_message()
            return path
        except Exception:
            raise
        finally:
            pass
