"""SpeechGateNode gate semantics, OBSERVE pass-through and node contract."""

import numpy as np

from src.dsp_core import AudioNode, NodeImplementationStatus
from src.dsp_math import DspUnitConverter
from tests.support.labeled_speech_segment import LabeledSpeechSegment
from tests.support.m13_plan_loader import M13PlanLoader
from tests.support.oracle_probability_builder import OracleProbabilityBuilder
from tests.support.scripted_vad_runner import ScriptedVadRunner
from tests.support.speech_gate_harness import SpeechGateHarness as H
from tests.support.speech_gate_test_constants import SpeechGateTestConstants as K

SECONDS = 2.0


class TestSpeechGateNode:
    """Gate, observe, latency reporting, interfaces."""

    @staticmethod
    def c_Params(lookahead: int = 40) -> dict:
        """Neutral custom params: no onset debounce, short hold, fixed lookahead."""
        try:
            return {
                K.KEY_PRESET: K.PRESET_CUSTOM,
                K.KEY_ONSET: 0.0,
                K.KEY_HANGOVER: 0.0,
                K.KEY_MIN_HOLD: 0.0,
                K.KEY_SMOOTH: 0.0,
                K.KEY_LOOKAHEAD: lookahead,
            }
        except Exception:
            raise
        finally:
            pass

    def test_node_contract_and_interfaces(self) -> None:
        """Node id, status and capability interfaces match the plan."""
        try:
            node = H.s_Make(ScriptedVadRunner(H.s_Flat(10, 0.9)))
            ids = M13PlanLoader.s_Require(K.MODULE_CORE, "NodeIds")
            src_i = M13PlanLoader.s_Require(K.MODULE_CORE, "IVoiceActivitySource")
            wrk_i = M13PlanLoader.s_Require(K.MODULE_CORE, "IAsyncWorkerNode")
            assert isinstance(node, AudioNode) and isinstance(node, src_i)
            assert isinstance(node, wrk_i)
            assert node.m_get_node_id() == ids.SPEECH_GATE == "speech_gate"
            assert node.m_get_implementation_status() == NodeImplementationStatus.IMPLEMENTED
            assert node.m_is_async_worker_running() is False
        except Exception:
            raise
        finally:
            pass

    def test_closed_gate_outputs_digital_silence_below_minus_90_dbfs(self) -> None:
        """Constant P(speech) = 0.02 -> output below -90 dBFS after warm-up."""
        try:
            node = H.s_Make(ScriptedVadRunner(H.s_Flat(400, 0.02)), self.c_Params())
            out = H.s_Run(node, H.s_Tone(SECONDS))
            tail = out[-K.RATE // 2 :]
            rms = float(np.sqrt(np.mean(tail.astype(np.float64) ** 2)))
            assert DspUnitConverter.s_LinearToDb(rms, floor_db=-200.0) < K.CLOSED_MAX_DBFS
            assert H.s_Metric(node, K.TEL_ACTIVE) in (False, 0)
        except Exception:
            raise
        finally:
            pass

    def test_open_gate_is_unity_after_delay_alignment(self) -> None:
        """Open gate returns the input delayed by L samples, level within +-0.1 dB."""
        try:
            la_ms = 40
            node = H.s_Make(ScriptedVadRunner(H.s_Flat(400, 0.95)), self.c_Params(la_ms))
            sig = H.s_Tone(SECONDS)
            out = H.s_Run(node, sig)
            lag = int(la_ms * K.RATE / 1000)
            a, b = out[-K.RATE // 2 :], sig[-K.RATE // 2 - lag : -lag]
            db = DspUnitConverter.s_LinearToDb(
                float(
                    np.sqrt(np.mean(a.astype(np.float64) ** 2) / np.mean(b.astype(np.float64) ** 2))
                ),
                floor_db=-200.0,
            )
            assert abs(db) <= K.OPEN_DB_TOL
            np.testing.assert_allclose(a, b, atol=1e-4)
        except Exception:
            raise
        finally:
            pass

    def test_observe_mode_is_bit_exact_passthrough_with_zero_latency(self) -> None:
        """OBSERVE returns the input unchanged and reports 0 latency even when decisions close."""
        try:
            params = {**self.c_Params(), K.KEY_GATE_MODE: K.MODE_OBSERVE}
            node = H.s_Make(ScriptedVadRunner(H.s_Flat(400, 0.02)), params)
            sig = H.s_Tone(1.0)
            out = H.s_Run(node, sig)
            np.testing.assert_array_equal(out, sig)
            assert node.m_get_latency_samples() == 0
        except Exception:
            raise
        finally:
            pass

    def test_latency_reports_lookahead_in_samples_for_every_choice(self) -> None:
        """m_get_latency_samples == lookaheadMs * fs in GATE mode and matches telemetry."""
        try:
            for ms in K.LOOKAHEAD_CHOICES_MS:
                node = H.s_Make(ScriptedVadRunner(H.s_Flat(50, 0.9)), self.c_Params(ms))
                H.s_Run(node, H.s_Tone(0.1))
                expected = int(ms * K.RATE / 1000)
                assert node.m_get_latency_samples() == expected
                assert H.s_Metric(node, K.TEL_LATENCY) == expected
        except Exception:
            raise
        finally:
            pass

    def test_speech_segment_opens_and_closes_around_label(self) -> None:
        """Oracle detector: output energy appears with the labelled word and vanishes after it."""
        try:
            segs = [LabeledSpeechSegment(0.8, 1.4)]
            probs = OracleProbabilityBuilder.s_Build(
                segs, int(SECONDS * K.RATE), K.RATE, K.HOP_20MS
            )
            node = H.s_Make(ScriptedVadRunner(probs, K.HOP_20MS), self.c_Params(40))
            out = H.s_Run(node, H.s_Tone(SECONDS))
            lag = int(0.040 * K.RATE)
            inside = out[int(0.9 * K.RATE) + lag : int(1.3 * K.RATE) + lag]
            outside = out[int(1.6 * K.RATE) + lag :]
            assert float(np.sqrt(np.mean(inside**2))) > 0.15
            assert float(np.max(np.abs(outside))) < 1e-3
        except Exception:
            raise
        finally:
            pass
