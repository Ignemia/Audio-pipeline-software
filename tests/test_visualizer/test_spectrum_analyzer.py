"""RTA-R5, R6, R7, R10 and R11: tap and analyzer service behind a real pipeline."""

import sys
import threading
import tracemalloc
from itertools import pairwise

import numpy as np
import pytest

from src.dsp_graph import AudioGraphService, GraphEdge
from src.dsp_graph.audio_tap_fan_out import AudioTapFanOut
from src.dsp_math import BlendedBandAnalyzer, FftEngine
from src.visualizer.spectrum_constants import SpectrumConstants
from src.visualizer.spectrum_tap import SpectrumTap
from tests.support.counting_lock import CountingLock
from tests.support.dummy_gain_node import DummyGainNode
from tests.support.eq_probe import EqProbe
from tests.support.sample_audio import SampleAudio
from tests.support.spectrum_reference import SpectrumReference as Ref
from tests.support.spectrum_rig import SpectrumRig

FLOOR_DB = -120.0
MAX_READS = 100_000  # a run needs about 2,000
STUCK_AFTER_S = 60.0  # a thread that does nothing for so long hangs
DOUBLE_DB = 20.0 * np.log10(2.0)


class TestSpectrumAnalyzer:
    """Frames of SpectrumAnalyzerService on simulated time."""

    @staticmethod
    def c_EqRig(gains: list[float]) -> SpectrumRig:
        """A rig with a real EqNode on the ten default bands."""
        try:
            node = EqProbe.c_Configured(list(EqProbe.BANDS_10), gains)
            assert node.m_get_node_id() == "eq"
            return SpectrumRig(node)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("index", [3, 5, 7])
    @pytest.mark.parametrize(("gain_db", "boost"), [(12.0, True), (-18.0, False)])
    def test_r5_boost_and_removal_show(self, index: int, gain_db: float, boost: bool) -> None:
        """RTA-R5: +12 +-1 dB at a boosted point, at least 40 dB down in a removed band."""
        try:
            gains = [0.0] * 10
            gains[index] = gain_db
            rig = self.c_EqRig(gains)
            noise = Ref.s_PeriodicNoise(8192, 14, 2)
            rig.m_process(noise[:24000])
            assert rig.m_service.m_start()
            frames = rig.m_play(noise[24000:])[20:]
            band = Ref.s_Nearest(frames[-1].m_freqs_hz, EqProbe.BANDS_10[index])
            shift = float(np.median([f.m_after_db[band] - f.m_before_db[band] for f in frames]))
            assert all(f.m_active for f in frames)
            assert abs(shift - 12.0) <= 1.0 if boost else shift <= -40.0
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("toggle_while_watching", [False, True])
    def test_r6_bypassed_equalizer_shows_both_sides_equal(
        self, toggle_while_watching: bool
    ) -> None:
        """RTA-R6: a bypassed equalizer adds nothing, from the start or switched off later."""
        try:
            rig = self.c_EqRig([12.0] * 10)
            noise = Ref.s_PeriodicNoise(8192, 24, 4)
            rig.m_service.m_start()
            if toggle_while_watching:
                lifted = rig.m_play(noise[:48000])[-1]
                assert np.median(lifted.m_after_db - lifted.m_before_db) > 9.0
            rig.m_eq.m_set_enabled(False)
            frame = rig.m_play(noise[48000:])[-1]
            assert frame.m_active
            # After a switch the old peaks fall until the live level (equal on both sides) holds.
            assert np.max(np.abs(frame.m_after_db - frame.m_before_db)) <= 0.1
        except Exception:
            raise
        finally:
            pass

    def test_r6_equalizer_outside_the_chain_is_inactive(self) -> None:
        """RTA-R6: not wired from the start, or unwired while watching."""
        try:
            tone = Ref.s_Tone(1000.0, 48000, 48000).astype(np.float32)
            outside = SpectrumRig(in_chain=False)
            outside.m_service.m_start()
            for frame in outside.m_play(tone):
                assert not frame.m_active and np.all(frame.m_after_db == FLOOR_DB)
            rig = SpectrumRig()
            rig.m_service.m_start()
            assert rig.m_play(tone)[-1].m_active
            graph = rig.m_pipeline.m_get_graph()
            assert isinstance(graph, AudioGraphService)
            graph.m_replace_edges([GraphEdge("input", "output")])
            frames = rig.m_play(np.tile(tone, 4))
            assert not frames[-1].m_active and np.all(frames[-1].m_before_db == FLOOR_DB)
        except Exception:
            raise
        finally:
            pass

    def test_r7_no_copy_without_a_viewer(self) -> None:
        """RTA-R7: nothing is collected before m_start or after m_stop."""
        try:
            rig = SpectrumRig()
            tone = Ref.s_Tone(1000.0, 4800, 48000).astype(np.float32)
            buffers = np.zeros(8192, np.float32), np.zeros(8192, np.float32)
            rig.m_process(tone)
            assert rig.m_tap.m_read_into(*buffers) == 0 and rig.m_tap.m_get_block_length() == 0
            assert rig.m_service.m_start()
            rig.m_process(tone)
            assert rig.m_service.m_stop() and not rig.m_tap.m_is_armed()
            assert rig.m_tap.m_read_into(*buffers) == 4800
            rig.m_process(tone)
            assert rig.m_tap.m_read_into(*buffers) == 0
        except Exception:
            raise
        finally:
            pass

    def test_r7_audio_path_only_copies(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """RTA-R7: no FFT, no lock and no block-sized allocation, full buffers included."""
        try:
            transforms: list[int] = []

            def count_transform(*args: object, **kwargs: object) -> bool:
                """Stand in for both FFT entry points and record that one was called."""
                _ = (args, kwargs)
                transforms.append(1)
                return True

            monkeypatch.setattr(FftEngine, "s_Rfft", count_transform)
            monkeypatch.setattr(np.fft, "rfft", count_transform)
            lock = CountingLock()
            monkeypatch.setattr(threading, "Lock", lambda: lock)
            monkeypatch.setattr(threading, "RLock", lambda: lock)
            fan_out, tap = AudioTapFanOut(), SpectrumTap()
            assert fan_out.m_add_sink(tap) and tap.m_arm(True)
            block = np.zeros(4096, dtype=np.float32)

            def run_blocks(count: int) -> int:
                """Offer count blocks the way the pipeline does."""
                for _ in range(count):
                    fan_out.m_begin_block()
                    fan_out.m_offer("raw", block)
                    fan_out.m_offer("eq", block)
                return count

            run_blocks(50)
            lock.m_acquired = 0  # adding a listener may lock, offering a block may not
            tracemalloc.start()
            peaks: list[int] = []
            for _ in range(20):  # each round writes into emptied buffers and then overflows them
                tap.m_flush()
                tracemalloc.reset_peak()
                held = tracemalloc.get_traced_memory()[0]
                run_blocks(50)
                peaks.append(tracemalloc.get_traced_memory()[1] - held)
            assert max(peaks) < block.nbytes // 2
            assert tap.m_get_dropped_blocks() > 0 and transforms == [] and lock.m_acquired == 0
        except Exception:
            raise
        finally:
            if tracemalloc.is_tracing():
                tracemalloc.stop()

    def test_opening_on_a_steady_tone_shows_only_the_tone(self) -> None:
        """The first pictures must not smear the start of the collected audio over all bands."""
        try:
            rig = SpectrumRig()
            tone = Ref.s_Tone(1000.0, 48000, 48000).astype(np.float32)
            rig.m_process(tone)
            assert rig.m_service.m_start()
            frames = rig.m_play(tone)
            far = np.abs(np.log2(frames[0].m_freqs_hz / 1000.0)) > 2.0
            assert max(float(np.max(f.m_before_db[far])) for f in frames) < -90.0
            assert float(np.max(frames[-1].m_before_db)) > -1.0
        except Exception:
            raise
        finally:
            pass

    def test_tap_stores_only_complete_pairs(self) -> None:
        """No pair without an input of the same length; a full buffer drops both sides."""
        try:
            tap = SpectrumTap()
            tap.m_arm(True)
            assert not tap.m_offer("eq", np.ones(4, np.float32))
            tap.m_offer("raw", np.ones(8, np.float32))
            assert not tap.m_offer("eq", np.ones(4, np.float32))
            block = np.ones(1000, np.float32)
            stored = 0
            for _ in range(70):
                tap.m_offer("raw", block)
                stored += tap.m_offer("eq", block * 2.0)
            assert stored == SpectrumConstants.RING_CAPACITY // 1000
            assert tap.m_get_dropped_blocks() == 70 - stored
            entered, left = np.zeros(70000, np.float32), np.zeros(70000, np.float32)
            assert tap.m_read_into(entered, left) == stored * 1000
            assert np.all(entered[: stored * 1000] == 1.0) and np.all(left[: stored * 1000] == 2.0)
        except Exception:
            raise
        finally:
            pass

    def test_r11_sides_stay_aligned_between_two_threads(self) -> None:
        """RTA-R11: reading, skipping and flushing while blocks arrive never shifts one side."""
        interval = sys.getswitchinterval()
        enough, arrived = threading.Event(), threading.Event()
        producer: threading.Thread | None = None
        try:
            sys.setswitchinterval(1e-5)
            tap = SpectrumTap()
            tap.m_arm(True)

            def produce() -> bool:
                """Offer numbered blocks until the reader is done; output = negated input."""
                index = 0
                while not enough.is_set():
                    first = (index % 1000) * 480
                    block = np.arange(first, first + 480, dtype=np.float32)
                    tap.m_offer("raw", block)
                    if tap.m_offer("eq", -block):
                        arrived.set()
                    index += 1
                return True

            producer = threading.Thread(target=produce, daemon=True)
            producer.start()
            entered, left = np.zeros(2048, np.float32), np.zeros(2048, np.float32)
            chooser = np.random.default_rng(5)
            checked = 0
            for _ in range(MAX_READS):  # counted, not timed: the machine may be slow
                if checked >= 1_000_000:
                    break
                action = chooser.integers(20)
                if action == 0:
                    tap.m_flush()
                elif action == 1:
                    tap.m_skip_to_newest(int(chooser.integers(4096)))
                count = tap.m_read_into(entered, left)
                assert np.array_equal(left[:count], -entered[:count])
                checked += count
                if count == 0:  # the buffer is empty, so the next block is stored and wakes us
                    assert arrived.wait(STUCK_AFTER_S), "no block arrives any more"
                    arrived.clear()
            enough.set()
            producer.join(STUCK_AFTER_S)
            assert checked >= 1_000_000 and not producer.is_alive()
        except Exception:
            raise
        finally:
            enough.set()
            if producer is not None and producer.is_alive():
                producer.join(STUCK_AFTER_S)
            sys.setswitchinterval(interval)

    def test_r11_flat_gain_is_exact_through_overflow_and_slow_reading(self) -> None:
        """RTA-R11: x2 shows as 6.02 +-0.1 dB, also after the reader fell far behind."""
        try:
            rig = SpectrumRig(DummyGainNode("eq", "Eq", 2.0))
            speech = SampleAudio.s_Seconds(12.0) * np.float32(0.5)
            rig.m_service.m_start()
            worst = 0.0
            compared = 0
            frames = rig.m_play(speech[:96000])
            rig.m_process(speech[96000:288000])
            assert rig.m_tap.m_get_dropped_blocks() > 0
            frames += [rig.m_frame()] + rig.m_play(speech[288000:])
            for start in range(0, 96000, 3 * 480):
                rig.m_process(speech[start : start + 3 * 480])
                frames.append(rig.m_frame())
            for frame in frames:
                seen = frame.m_before_db > -90.0
                if seen.any():
                    difference = (frame.m_after_db - frame.m_before_db)[seen]
                    worst = max(worst, float(np.abs(difference - DOUBLE_DB).max()))
                    compared += int(seen.sum())
            assert compared > 10000 and worst <= 0.1
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("chain", [("input", "up", "eq"), ("input", "eq", "up")])
    def test_before_is_what_enters_the_equalizer(self, chain: tuple[str, ...]) -> None:
        """Wherever a x4 gain sits, the sides differ by exactly the x2 of the equalizer."""
        try:
            rig = SpectrumRig(DummyGainNode("eq", "Eq", 2.0))
            graph = rig.m_pipeline.m_get_graph()
            assert isinstance(graph, AudioGraphService)
            graph.m_register_node(DummyGainNode("up", "Up", 4.0))
            path = [*chain, "output"]
            graph.m_replace_edges([GraphEdge(a, b) for a, b in pairwise(path)])
            tone = (0.1 * Ref.s_Tone(1000.0, 48000, 48000)).astype(np.float32)
            rig.m_service.m_start()
            frame = rig.m_play(tone)[-1]
            band = Ref.s_Nearest(frame.m_freqs_hz, 1000.0)
            expected_db = -20.0 if chain[1] == "eq" else -20.0 + 2 * DOUBLE_DB
            assert abs(frame.m_before_db[band] - expected_db) <= 0.5
            assert abs(frame.m_after_db[band] - frame.m_before_db[band] - DOUBLE_DB) <= 0.1
        except Exception:
            raise
        finally:
            pass

    def test_r10_silence_and_stopped_engine_fall_to_nothing(self) -> None:
        """RTA-R10 and R4: stale after 0.25 s, then down at 35 dB/s to the floor."""
        try:
            rig = SpectrumRig()
            tone = Ref.s_Tone(1000.0, 48000, 48000).astype(np.float32)
            rig.m_service.m_start()
            band = Ref.s_Nearest(Ref.c_Centers(48000), 1000.0)
            assert abs(rig.m_play(tone)[-1].m_after_db[band]) <= 0.5
            muted = rig.m_play(np.zeros(48000 * 4, np.float32))
            assert muted[-1].m_active and np.all(muted[-1].m_after_db == FLOOR_DB)
            rig.m_play(tone)
            fed_s = rig.m_clock.m_now()
            frames, times = [], []
            while rig.m_clock.m_now() < fed_s + 4.5:
                frames += rig.m_idle(SpectrumRig.FRAME_S)
                times.append(rig.m_clock.m_now() - fed_s)
            stamped = list(zip(times, frames, strict=True))
            assert all(f.m_active for at, f in stamped if at <= 0.2)
            assert not any(f.m_active for at, f in stamped if at > 0.3)
            levels = [float(f.m_after_db[band]) for f in frames]
            assert all(later <= earlier for earlier, later in pairwise(levels))
            falling = [(at, db) for at, db in zip(times, levels, strict=True) if 0.4 <= at <= 3.0]
            slope = (falling[0][1] - falling[-1][1]) / (falling[-1][0] - falling[0][0])
            assert abs(slope - 35.0) <= 2.0
            assert np.all(frames[-1].m_after_db == FLOOR_DB)
        except Exception:
            raise
        finally:
            pass

    def test_r10_old_audio_does_not_return_after_a_gap(self) -> None:
        """A tone from before an engine stop must not show again when silence resumes."""
        try:
            rig = SpectrumRig()
            rig.m_service.m_start()
            rig.m_play(Ref.s_Tone(1000.0, 48000, 48000).astype(np.float32))
            assert not rig.m_idle(5.0)[-1].m_active
            frames = rig.m_play(np.zeros(4800, np.float32))
            assert frames[-1].m_active
            for frame in frames:
                assert frame.m_before_db.max() == FLOOR_DB and frame.m_after_db.max() == FLOOR_DB
        except Exception:
            raise
        finally:
            pass

    def test_restart_begins_with_an_empty_picture(self) -> None:
        """A second viewer session starts at the floor, without the audio of the first."""
        try:
            rig = SpectrumRig()
            rig.m_service.m_start()
            rig.m_play(Ref.s_Tone(1000.0, 48000, 48000).astype(np.float32))
            assert rig.m_service.m_stop() and rig.m_service.m_start()
            first = rig.m_frame()
            assert not first.m_active and np.all(first.m_after_db == FLOOR_DB)
            quiet = rig.m_play(np.zeros(4800, np.float32))[-1]
            assert quiet.m_active and np.all(quiet.m_before_db == FLOOR_DB)
        except Exception:
            raise
        finally:
            pass

    def test_long_blocks_do_not_blink(self) -> None:
        """8192 samples at 8 kHz arrive once a second: active between them, stale after two."""
        try:
            rig = SpectrumRig(rate=8000, block=8192)
            tone = Ref.s_Tone(1000.0, 8192 * 6, 8000).astype(np.float32)
            rig.m_service.m_start()
            frames = rig.m_play(tone)
            first = next(i for i, frame in enumerate(frames) if frame.m_active)
            assert first <= 32 and all(frame.m_active for frame in frames[first:])
            band = Ref.s_Nearest(frames[-1].m_freqs_hz, 1000.0)
            assert abs(frames[-1].m_after_db[band]) <= 0.5
            later = rig.m_idle(2.2)
            assert later[int(1.9 * 30)].m_active and not later[-1].m_active
        except Exception:
            raise
        finally:
            pass

    def test_r8_rate_change_switches_bands_and_drops_old_audio(self) -> None:
        """RTA-R8: 48 kHz to 16 kHz and 192 kHz while watching."""
        try:
            rig = SpectrumRig()
            rig.m_service.m_start()
            rig.m_play(Ref.s_Tone(1000.0, 48000, 48000).astype(np.float32))
            for rate in (16000, 192000):
                rig.m_rate = rate
                assert rig.m_pipeline.m_update_sample_rate(rate).m_is_ok()
                changed = rig.m_frame()
                assert not changed.m_active and np.all(changed.m_after_db == FLOOR_DB)
                assert np.allclose(changed.m_freqs_hz, Ref.c_Centers(rate))
                frame = rig.m_play(Ref.s_Tone(3000.0, rate, rate).astype(np.float32))[-1]
                band = Ref.s_Nearest(frame.m_freqs_hz, 3000.0)
                near = frame.m_after_db[band - 1 : band + 2].max()
                assert frame.m_active and abs(near) <= 0.5
        except Exception:
            raise
        finally:
            pass

    def test_a_broken_analyzer_raises_instead_of_showing_silence(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """RTA-R10: silence is a measurement; a failure reaches the stream, which logs it."""
        try:
            rig = SpectrumRig()
            assert rig.m_service.m_start()
            rig.m_process(Ref.s_Tone(1000.0, 48000, 48000).astype(np.float32))
            with monkeypatch.context() as patch:
                patch.setattr(BlendedBandAnalyzer, "m_analyze_into", lambda *_: 0)
                with pytest.raises(RuntimeError):
                    rig.m_frame()

            def fail_to_read(*_: object) -> int:
                """Stand in for a reader that breaks."""
                raise ValueError("broken")

            with monkeypatch.context() as patch:
                patch.setattr(SpectrumTap, "m_read_into", fail_to_read)
                with pytest.raises(RuntimeError):
                    rig.m_frame()
            assert rig.m_frame().m_active
        except Exception:
            raise
        finally:
            pass
