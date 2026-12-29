"""The rule that decides from a benchmark report whether a trained model may ship."""

from src.dsp_core import ServiceResult, StatusCode
from tools.vad_training.enums import VocalStyle
from tools.vad_training.vad_training_constants import VadTrainingConstants


class VadAcceptanceGate:
    """Gate T-13002-09: F1 within 2 points of Silero, better on whisper and yell."""

    ACCEPT_F1_DELTA: float = 0.02

    @staticmethod
    def s_Check(report: dict[str, float]) -> ServiceResult[bool]:
        """OK when the report's model meets the gate, else an ERROR that says why not."""
        try:
            model = f"{VadTrainingConstants.BENCHMARK_MODEL_KEY}."
            reference = f"{VadTrainingConstants.BENCHMARK_REFERENCE_KEY}."
            f1_key = VadTrainingConstants.REPORT_F1_KEY
            gap = report[reference + f1_key] - report[model + f1_key]
            if gap > VadAcceptanceGate.ACCEPT_F1_DELTA:
                return ServiceResult.s_Err(f"F1 is {gap:.3f} below Silero", StatusCode.ERROR, False)
            for style in (VocalStyle.WHISPER, VocalStyle.YELL):
                key = f"{VadTrainingConstants.REPORT_STYLE_PREFIX}{style.value}.{f1_key}"
                if report[model + key] <= report[reference + key]:
                    failed = f"not better than Silero on {style.value}"
                    return ServiceResult.s_Err(failed, StatusCode.ERROR, False)
            return ServiceResult.s_Ok(True, "acceptance gate met")
        except KeyError as exc:
            missing = f"acceptance needs {exc} (Silero model, whisper and yell clips)"
            return ServiceResult.s_Err(missing, StatusCode.ERROR, False)
        except Exception as exc:
            return ServiceResult.s_Err(f"Acceptance failed: {exc}", StatusCode.ERROR, False)
        finally:
            pass
