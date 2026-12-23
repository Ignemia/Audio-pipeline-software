"""The pinned list of models the app may download."""

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_inference.enums import ModelAssetId
from src.dsp_inference.inference_constants import InferenceConstants as C
from src.dsp_inference.model_asset_spec import ModelAssetSpec


class ModelAssetCatalog:
    """Known models in display order."""

    @staticmethod
    def s_All() -> tuple[ModelAssetSpec, ...]:
        """Return every spec."""
        try:
            dpdfnet = f"{C.DPDFNET_URL_PREFIX}{C.DPDFNET_REVISION}/onnx/"
            return (
                ModelAssetSpec(
                    ModelAssetId.DPDFNET_8.value,
                    "DPDFNet-8 (48 kHz)",
                    C.DPDFNET8_FILE_NAME,
                    dpdfnet + C.DPDFNET8_FILE_NAME,
                    C.DPDFNET8_SHA256,
                    C.DPDFNET8_SIZE_BYTES,
                    "Apache-2.0",
                    C.DPDFNET_LICENSE_URL,
                    True,
                ),
                ModelAssetSpec(
                    ModelAssetId.DPDFNET_2.value,
                    "DPDFNet-2 (48 kHz)",
                    C.DPDFNET2_FILE_NAME,
                    dpdfnet + C.DPDFNET2_FILE_NAME,
                    C.DPDFNET2_SHA256,
                    C.DPDFNET2_SIZE_BYTES,
                    "Apache-2.0",
                    C.DPDFNET_LICENSE_URL,
                    True,
                ),
                ModelAssetSpec(
                    ModelAssetId.FASTENHANCER_S.value,
                    "FastEnhancer-S (48 kHz)",
                    C.FASTENHANCER_S_FILE_NAME,
                    C.FASTENHANCER_URL_PREFIX + C.FASTENHANCER_S_FILE_NAME,
                    C.FASTENHANCER_S_SHA256,
                    C.FASTENHANCER_S_SIZE_BYTES,
                    "MIT",
                    C.FASTENHANCER_LICENSE_URL,
                    True,
                ),
                ModelAssetSpec(
                    ModelAssetId.FASTENHANCER_M.value,
                    "FastEnhancer-M (48 kHz)",
                    C.FASTENHANCER_M_FILE_NAME,
                    C.FASTENHANCER_URL_PREFIX + C.FASTENHANCER_M_FILE_NAME,
                    C.FASTENHANCER_M_SHA256,
                    C.FASTENHANCER_M_SIZE_BYTES,
                    "MIT",
                    C.FASTENHANCER_LICENSE_URL,
                    True,
                ),
                ModelAssetSpec(
                    ModelAssetId.SILERO.value,
                    "Silero VAD",
                    C.SILERO_FILE_NAME,
                    C.SILERO_UPSTREAM_URL,
                    C.SILERO_SHA256,
                    C.SILERO_SIZE_BYTES,
                    "MIT",
                    "https://raw.githubusercontent.com/snakers4/silero-vad/"
                    f"{C.SILERO_UPSTREAM_COMMIT}/LICENSE",
                    True,
                ),
            )
        except Exception as exc:
            raise RuntimeError("Failed to build the model catalog") from exc
        finally:
            pass

    @staticmethod
    def s_Get(model_id: str) -> ServiceResult[ModelAssetSpec]:
        """Return the spec for an id, or an error."""
        try:
            for spec in ModelAssetCatalog.s_All():
                if spec.m_model_id == model_id:
                    return ServiceResult.s_Ok(spec, "")
            return ServiceResult.s_Err(f"{C.MSG_UNKNOWN_MODEL}: {model_id}", StatusCode.ERROR)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR)
        finally:
            pass
