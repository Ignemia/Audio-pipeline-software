"""Gate-open segments vs HUMAN-LABELLED recordings (+-20 ms). Skipped until labelled data exists."""

import importlib.util
from pathlib import Path

import numpy as np
import pytest
from scipy.io import wavfile

from src.dsp_inference import ModelAssetId
from src.dsp_nodes.speech_gate import SpeechGateNode, VadExecutionMode
from tests.support.gate_segment_validator import GateSegmentValidator
from tests.support.required_model_file import RequiredModelFile
from tests.support.speech_gate_harness import SpeechGateHarness as H
from tests.support.speech_gate_test_constants import SpeechGateTestConstants as K
from tests.support.speech_label_reader import SpeechLabelReader

pytestmark = pytest.mark.validation


CORPUS = Path(__file__).resolve().parents[2] / K.LABEL_CORPUS_DIR
HANG_MS, REL_MS, LOOK_MS = 300.0, 40.0, 150


class TestGateLabeledCorpus:
    """Drop `<name>.wav` + `<name>.labels.json|.labels.txt` into tests/samples/vad/ to activate.

    Label format: see SpeechLabelReader. Backend: Silero when fetched (else heuristic).
    Policy: the gate
    must never open later than +20 ms after a label start (no clipped word), may open up to the
    lookahead early (pre-roll), must not close earlier than 20 ms before a label end, and may close
    at most hangover + release + 20 ms after it. No missed or spurious segments (gaps < 300 ms are
    bridged by the hangover and are labelled as one segment).
    """

    @staticmethod
    def c_Mono(path: Path) -> tuple:
        """Read a wav as mono float32 and return (samples, rate)."""
        try:
            rate, data = wavfile.read(str(path))
            arr = data.astype(np.float32)
            if data.dtype == np.int16:
                arr = arr / 32768.0
            if arr.ndim > 1:
                arr = arr[:, 0]
            return np.ascontiguousarray(arr), rate
        except Exception:
            raise
        finally:
            pass

    def test_every_labelled_recording_opens_on_the_labelled_segments(self) -> None:
        """For each labelled recording the detected open segments match the labels within 20 ms."""
        try:
            pairs = SpeechLabelReader.s_DiscoverCorpus(CORPUS)
            if not pairs:
                pytest.skip(f"no labelled recordings in {K.LABEL_CORPUS_DIR} yet")
            backend = (
                K.BACKEND_SILERO if importlib.util.find_spec("onnxruntime") else K.BACKEND_HEURISTIC
            )
            if backend == K.BACKEND_SILERO:
                RequiredModelFile.s_Path(ModelAssetId.SILERO)
            failures: list[str] = []
            for wav, label in pairs:
                sig, rate = self.c_Mono(wav)
                node = SpeechGateNode(sample_rate=rate, execution_mode=VadExecutionMode.SYNCHRONOUS)
                res = node.m_apply_parameter_batch(
                    {
                        K.KEY_BACKEND: backend,
                        K.KEY_PRESET: K.PRESET_CUSTOM,
                        K.KEY_ONSET: 0.0,
                        K.KEY_HANGOVER: HANG_MS,
                        K.KEY_RELEASE: REL_MS,
                        K.KEY_LOOKAHEAD: LOOK_MS,
                        K.KEY_ATTACK: 1.0,
                        K.KEY_SMOOTH: 0.0,
                    }
                )
                assert res.m_is_ok(), f"{backend}: {res.m_get_message()}"
                out = H.s_Run(node, sig)
                lag = int(LOOK_MS * rate / 1000)
                ref = np.concatenate((np.zeros(lag, np.float32), sig))[: sig.shape[0]]
                mask = GateSegmentValidator.s_MaskFromAudio(out, ref, rate)
                mask[: int(0.3 * rate)] = False
                det = GateSegmentValidator.s_Shift(
                    GateSegmentValidator.s_MaskToSegments(mask, rate), -lag / rate
                )
                labels = SpeechLabelReader.s_Read(label)
                rep = GateSegmentValidator.s_Compare(
                    det,
                    labels,
                    tol_s=K.TOL_S + K.BLOCK_SLACK_S,
                    onset_early_allow_s=LOOK_MS / 1000.0,
                    offset_late_allow_s=(HANG_MS + REL_MS) / 1000.0,
                )
                if not rep.m_is_pass():
                    failures.append(f"{wav.name}: {rep.m_summary()}")
            assert failures == [], "\n".join(failures)
        except Exception:
            raise
        finally:
            pass
