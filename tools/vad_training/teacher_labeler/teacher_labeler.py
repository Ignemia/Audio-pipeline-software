"""Frame labels from a teacher detector (Silero) run on CLEAN speech with on/off hysteresis."""

from typing import Any

import numpy as np

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_nodes.speech_gate import (
    IVadRunnerFactory,
    VadBackendId,
    VadOutputColumn,
    VadRunnerFactory,
)
from tools.vad_training.vad_training_constants import VadTrainingConstants


class TeacherLabeler:
    """Runs the teacher at its own hop and maps decisions onto the 20 ms training grid."""

    def __init__(
        self,
        runner: Any = None,
        on_threshold: float = VadTrainingConstants.TEACHER_ON,
        off_threshold: float = VadTrainingConstants.TEACHER_OFF,
        factory: IVadRunnerFactory | None = None,
    ) -> None:
        """Bind a runner (default: Silero via the factory) and the hysteresis thresholds."""
        try:
            self.__m_runner: Any = runner
            self.__m_factory: IVadRunnerFactory = factory or VadRunnerFactory()
            self.__m_on: float = on_threshold
            self.__m_off: float = off_threshold
        except Exception as exc:
            raise RuntimeError("Failed to initialize TeacherLabeler") from exc
        finally:
            pass

    def m_label(self, clean: np.ndarray) -> ServiceResult[np.ndarray]:
        """Return float32 labels (0/1) per 20 ms frame, or an ERROR when no teacher is available."""
        try:
            runner = self.__m_runner
            if runner is None:
                created = self.__m_factory.m_create(VadBackendId.SILERO_ONNX, "")
                runner = created.m_get_data()
                if created.m_is_err() or runner is None:
                    return ServiceResult.s_Err(created.m_get_message(), StatusCode.ERROR)
                self.__m_runner = runner
            runner.m_reset()
            hop = int(runner.m_get_hop_samples())
            n_hops = clean.shape[0] // hop
            out = np.zeros(len(VadOutputColumn), dtype=np.float32)
            decisions = np.zeros(max(n_hops, 1), dtype=np.float32)
            active = False
            for i in range(n_hops):
                runner.m_infer_into(clean[i * hop : (i + 1) * hop].astype(np.float32), out)
                p = float(out[VadOutputColumn.SPEECH])
                active = (p >= self.__m_on) if not active else (p > self.__m_off)
                decisions[i] = 1.0 if active else 0.0
            frames = clean.shape[0] // VadTrainingConstants.HOP_SAMPLES
            centers = (np.arange(frames) + 0.5) * VadTrainingConstants.HOP_SAMPLES
            index = np.clip((centers // hop).astype(np.int64), 0, decisions.shape[0] - 1)
            return ServiceResult.s_Ok(decisions[index], "teacher labels")
        except Exception as exc:
            return ServiceResult.s_Err(f"Teacher labelling failed: {exc}", StatusCode.ERROR)
        finally:
            pass
