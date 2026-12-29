"""A small pinned model with invented addresses."""

import hashlib

from src.dsp_inference import ModelAssetSpec


class StandInModelSpec:
    """Nothing of it can be downloaded without a scripted opener."""

    @staticmethod
    def s_Make(
        model_id: str, payload: bytes, file_name: str = "", sha256: str = ""
    ) -> ModelAssetSpec:
        """Pin payload under model_id; sha256 replaces the hash that belongs to it."""
        try:
            return ModelAssetSpec(
                model_id,
                model_id,
                file_name or f"{model_id}.onnx",
                f"https://example.invalid/{model_id}.onnx",
                sha256 or hashlib.sha256(payload).hexdigest(),
                len(payload),
                "MIT",
                f"https://example.invalid/{model_id}-license",
                True,
            )
        except Exception:
            raise
        finally:
            pass
