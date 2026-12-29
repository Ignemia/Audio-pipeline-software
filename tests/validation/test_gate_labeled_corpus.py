"""The speech gate with the real Silero model against recordings with known speech times.

The labels were NOT made by hand. Each recording is put together from pieces of the clean clips in
tests/samples with pauses of known length (SplicedSpeechRecording), so where a piece lies is exact.
Where speech starts and ends in the clip comes from its level curve (SplicedSpeechConstants), which
knows nothing of the detector; the first test checks the table against that curve.
"""

import itertools
from pathlib import Path

import numpy as np
import pytest

from src.dsp_inference import ModelAssetCatalog, ModelAssetId, ModelAssetLocator
from src.dsp_nodes.speech_gate import SpeechGateNode
from tests.support.gate_segment_validator import GateSegmentValidator
from tests.support.labeled_speech_segment import LabeledSpeechSegment
from tests.support.speech_gate_harness import SpeechGateHarness
from tests.support.speech_gate_test_constants import SpeechGateTestConstants as Keys
from tests.support.spliced_speech_constants import SplicedSpeechConstants
from tests.support.spliced_speech_recording import SplicedSpeechRecording

pytestmark = pytest.mark.validation

HANGOVER_MS, RELEASE_MS, LOOKAHEAD_MS = 300.0, 40.0, 150
WARM_UP_S = 0.5  # the gate is open until the detector is ready; the first piece starts at 1 s

# (Noise below the speech in dB, whether it is the noise of the noisy twin, else white.)
QUIET_ROOM = (50.0, False)
NOISES = ((20.0, True), (10.0, True), (20.0, False))
# Silero decides once per 32 ms, so what it hears depends on where the speech lies in its hops.
LATER_S = (0.0, 0.008, 0.016, 0.024)
# Word ends fade below the noise, so single boundaries move; measured 1.7 %, about half the limit.
MAX_WRONG_SHARE_IN_NOISE = 0.03


class TestGateLabeledCorpus:
    """Limits of a boundary, each with 20 ms tolerance (plus one block and the 2 ms level window).

    Start: never later, so no word is clipped; earlier by up to the lookahead, which plays what
    was before the decision. End: not before the piece ends; later by up to hangover and release,
    which the gate waits on purpose. An opening without speech counts as a wrong boundary.
    """

    @staticmethod
    def c_OpenSegments(signal: np.ndarray) -> list[LabeledSpeechSegment]:
        """Run the gate and return where it was open, in the time of the input."""
        try:
            node = SpeechGateNode(sample_rate=Keys.RATE)
            applied = node.m_apply_parameter_batch(
                {
                    Keys.KEY_BACKEND: Keys.BACKEND_SILERO,
                    Keys.KEY_PRESET: Keys.PRESET_CUSTOM,
                    Keys.KEY_ONSET: 0.0,
                    Keys.KEY_HANGOVER: HANGOVER_MS,
                    Keys.KEY_RELEASE: RELEASE_MS,
                    Keys.KEY_LOOKAHEAD: LOOKAHEAD_MS,
                    Keys.KEY_ATTACK: 1.0,
                    Keys.KEY_SMOOTH: 0.0,
                }
            )
            assert applied.m_is_ok(), applied.m_get_message()
            output = SpeechGateHarness.s_Run(node, signal)
            running = SpeechGateHarness.s_Metric(node, "vad_backend")
            assert running == Keys.BACKEND_SILERO, "the simple detector ran instead of Silero"
            delay = LOOKAHEAD_MS * Keys.RATE // 1000
            delayed = np.concatenate((np.zeros(delay, np.float32), signal))[: signal.shape[0]]
            is_open = GateSegmentValidator.s_MaskFromAudio(output, delayed, Keys.RATE)
            is_open[: round(WARM_UP_S * Keys.RATE)] = False
            segments = GateSegmentValidator.s_MaskToSegments(is_open, Keys.RATE)
            return GateSegmentValidator.s_Shift(segments, -delay / Keys.RATE)
        except Exception:
            raise
        finally:
            pass

    def __m_check(self, noise: tuple[float, bool]) -> tuple[list[str], int, int]:
        """Return the wrong recordings, the wrong boundaries and all boundaries under one noise."""
        try:
            spec = ModelAssetCatalog.s_Get(ModelAssetId.SILERO.value).m_get_data()
            assert spec is not None
            is_there = Path(ModelAssetLocator.s_PathFor(spec)).is_file()
            assert is_there, (
                "Silero is missing, get it with: python tools/model_fetcher/__init__.py"
            )
            failures: list[str] = []
            wrong, boundaries = 0, 0
            for clip, later_s in itertools.product(SplicedSpeechConstants.PIECES_S, LATER_S):
                signal, labels = SplicedSpeechRecording.s_Build(clip, *noise, later_s)
                report = GateSegmentValidator.s_Compare(
                    self.c_OpenSegments(signal),
                    labels,
                    tol_s=Keys.TOL_S + Keys.BLOCK_SLACK_S,
                    onset_early_allow_s=LOOKAHEAD_MS / 1000.0,
                    offset_late_allow_s=(HANGOVER_MS + RELEASE_MS) / 1000.0,
                )
                boundaries += 2 * len(labels)
                wrong += len(report.m_failures) + 2 * report.m_missed + report.m_spurious
                if not report.m_is_pass():
                    failures.append(f"clip {clip} +{later_s} s, {noise}: {report.m_summary()}")
            return failures, wrong, boundaries
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("clip", SplicedSpeechConstants.PIECES_S)
    def test_the_pieces_start_and_end_where_the_level_curve_does(self, clip: int) -> None:
        """Loud in the first and last frame of a piece, quiet for 60 ms before and after it."""
        try:
            is_loud = SplicedSpeechRecording.s_IsLoudFrame(clip)
            frame_s = SplicedSpeechConstants.LEVEL_FRAME_S
            around = round(SplicedSpeechConstants.QUIET_AROUND_S / frame_s)
            for start_s, end_s in SplicedSpeechConstants.PIECES_S[clip]:
                first, end = round(start_s / frame_s), round(end_s / frame_s)
                assert is_loud[first] and is_loud[end - 1], (start_s, end_s)
                assert not is_loud[first - around : first].any(), start_s
                assert not is_loud[end : end + around].any(), end_s
        except Exception:
            raise
        finally:
            pass

    def test_in_a_quiet_room_every_boundary_is_right(self) -> None:
        """All recordings are checked before the test fails with every wrong one."""
        try:
            failures, _, _ = self.__m_check(QUIET_ROOM)
            assert failures == [], "\n".join(failures)
        except Exception:
            raise
        finally:
            pass

    def test_in_noise_nearly_every_boundary_is_right(self) -> None:
        """The same limits in ms; only a small share of the boundaries may miss them."""
        try:
            failures: list[str] = []
            wrong, boundaries = 0, 0
            for noise in NOISES:
                found, wrong_here, boundaries_here = self.__m_check(noise)
                failures += found
                wrong += wrong_here
                boundaries += boundaries_here
            share = wrong / boundaries
            print(f"{wrong} of {boundaries} boundaries wrong", *failures, sep="\n")
            assert share <= MAX_WRONG_SHARE_IN_NOISE, "\n".join([f"{share:.1%}", *failures])
        except Exception:
            raise
        finally:
            pass
