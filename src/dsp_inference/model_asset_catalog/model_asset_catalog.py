"""The pinned list of models the app may download."""

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_inference.enums import ModelAssetId
from src.dsp_inference.inference_constants import InferenceConstants
from src.dsp_inference.model_asset_spec import ModelAssetSpec


class ModelAssetCatalog:
    """Known models in display order."""

    @staticmethod
    def s_All() -> tuple[ModelAssetSpec, ...]:
        """Return every spec."""
        try:
            dpdfnet = (
                f"{InferenceConstants.DPDFNET_URL_PREFIX}{InferenceConstants.DPDFNET_REVISION}/onnx/"
            )
            return (
                ModelAssetSpec(
                    ModelAssetId.DPDFNET_8.value,
                    f"{InferenceConstants.DPDFNET8_NAME} {InferenceConstants.MODEL_RATE_LABEL}",
                    InferenceConstants.DPDFNET8_FILE_NAME,
                    dpdfnet + InferenceConstants.DPDFNET8_FILE_NAME,
                    InferenceConstants.DPDFNET8_SHA256,
                    InferenceConstants.DPDFNET8_SIZE_BYTES,
                    InferenceConstants.LICENSE_APACHE,
                    InferenceConstants.DPDFNET_LICENSE_URL,
                    True,
                ),
                ModelAssetSpec(
                    ModelAssetId.DPDFNET_2.value,
                    f"{InferenceConstants.DPDFNET2_NAME} {InferenceConstants.MODEL_RATE_LABEL}",
                    InferenceConstants.DPDFNET2_FILE_NAME,
                    dpdfnet + InferenceConstants.DPDFNET2_FILE_NAME,
                    InferenceConstants.DPDFNET2_SHA256,
                    InferenceConstants.DPDFNET2_SIZE_BYTES,
                    InferenceConstants.LICENSE_APACHE,
                    InferenceConstants.DPDFNET_LICENSE_URL,
                    True,
                ),
                ModelAssetSpec(
                    ModelAssetId.FASTENHANCER_S.value,
                    (
                        f"{InferenceConstants.FASTENHANCER_S_NAME} "
                        f"{InferenceConstants.MODEL_RATE_LABEL}"
                    ),
                    InferenceConstants.FASTENHANCER_S_FILE_NAME,
                    InferenceConstants.FASTENHANCER_URL_PREFIX
                    + InferenceConstants.FASTENHANCER_S_FILE_NAME,
                    InferenceConstants.FASTENHANCER_S_SHA256,
                    InferenceConstants.FASTENHANCER_S_SIZE_BYTES,
                    InferenceConstants.LICENSE_MIT,
                    InferenceConstants.FASTENHANCER_LICENSE_URL,
                    True,
                ),
                ModelAssetSpec(
                    ModelAssetId.FASTENHANCER_M.value,
                    (
                        f"{InferenceConstants.FASTENHANCER_M_NAME} "
                        f"{InferenceConstants.MODEL_RATE_LABEL}"
                    ),
                    InferenceConstants.FASTENHANCER_M_FILE_NAME,
                    InferenceConstants.FASTENHANCER_URL_PREFIX
                    + InferenceConstants.FASTENHANCER_M_FILE_NAME,
                    InferenceConstants.FASTENHANCER_M_SHA256,
                    InferenceConstants.FASTENHANCER_M_SIZE_BYTES,
                    InferenceConstants.LICENSE_MIT,
                    InferenceConstants.FASTENHANCER_LICENSE_URL,
                    True,
                ),
                ModelAssetSpec(
                    ModelAssetId.SILERO.value,
                    InferenceConstants.SILERO_NAME,
                    InferenceConstants.SILERO_FILE_NAME,
                    InferenceConstants.SILERO_UPSTREAM_URL,
                    InferenceConstants.SILERO_SHA256,
                    InferenceConstants.SILERO_SIZE_BYTES,
                    InferenceConstants.LICENSE_MIT,
                    InferenceConstants.SILERO_LICENSE_URL,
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
            return ServiceResult.s_Err(
                f"{InferenceConstants.MSG_UNKNOWN_MODEL}: {model_id}", StatusCode.NOT_FOUND
            )
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR)
        finally:
            pass
