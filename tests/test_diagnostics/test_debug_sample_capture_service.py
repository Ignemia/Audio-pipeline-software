"""Unit tests for DebugSampleCaptureService (arm, copy on the audio thread, write off-thread)."""

import itertools
import json
import shutil
import threading
import time
from pathlib import Path

import numpy as np
import pytest
from scipy.io import wavfile

from src.audio import Float32WavFileWriter
from src.common import AtomicFileWriter
from src.diagnostics import (
    DebugRetentionPolicy,
    DebugSampleCaptureService,
    DebugSampleManifest,
    DiagnosticsConstants,
    RuntimeLog,
    SampleCaptureState,
)
from src.dsp_core import ServiceResult, StatusCode
from tests.support.allocation_meter import AllocationMeter

KNOWN = frozenset({"input", "gate", "output"})


class TestDebugSampleCaptureService:
    """T-4003-10 / 11 / 12: allocation-free offers, bit-exact capture, validation and timeout."""

    @staticmethod
    def c_WaitDone(svc: DebugSampleCaptureService, capture_id: str, limit_s: float) -> str:
        """Wait until the capture leaves ARMED/WRITING and return its final state."""
        try:
            end = time.monotonic() + limit_s
            state = ""
            while time.monotonic() < end:
                manifest = svc.m_get_capture(capture_id).m_get_data()
                state = manifest.m_get_state().value if manifest is not None else ""
                if state in ("DONE", "FAILED"):
                    return state
                time.sleep(0.01)
            return state
        except Exception:
            return ""
        finally:
            pass

    def test_offer_allocates_nothing(self, tmp_path: Path) -> None:
        """An offered block goes straight into the prepared buffer, without a copy on the way."""
        try:
            svc = DebugSampleCaptureService(tmp_path, Float32WavFileWriter.s_Write)
            res = svc.m_request_capture(["raw", "gate"], 6.0, "alloc", KNOWN, 48000, {})
            assert res.m_is_ok()
            block = np.zeros(4096, dtype=np.float32)
            repeats = 20  # three rounds of 20 fit into the 6 s asked for
            stored: list[bool] = [False] * repeats
            calls = itertools.count()

            def offer() -> bool:
                """Offer one block and note whether it was taken."""
                stored[next(calls) % repeats] = svc.m_offer("gate", block)
                return True

            assert offer()  # everything that is made once exists now
            assert AllocationMeter.s_PeakBytes(offer, repeats) < 1024
            assert all(stored)
            svc.m_stop()
        except Exception:
            raise
        finally:
            pass

    def test_capture_is_bit_exact_float32(self, tmp_path: Path) -> None:
        """Known blocks offered for raw and gate come back bit-exact; manifest ends DONE."""
        try:
            svc = DebugSampleCaptureService(tmp_path, Float32WavFileWriter.s_Write)
            assert svc.m_start()
            req = svc.m_request_capture(["raw", "gate"], 1.0, "Bit Exact!", KNOWN, 1000, {"a": 1})
            manifest = req.m_get_data()
            assert req.m_is_ok() and manifest is not None
            assert manifest.m_get_capture_id().endswith("-bit-exact")
            rng = np.random.default_rng(3)
            raw = rng.standard_normal(1000).astype(np.float32)
            gate = (raw * 0.5).astype(np.float32)
            for i in range(0, 1000, 100):
                svc.m_offer("raw", raw[i : i + 100])
                svc.m_offer("gate", gate[i : i + 100])
                svc.m_offer("output", raw[i : i + 100])
            assert (
                not svc.m_is_armed()
                or self.c_WaitDone(svc, manifest.m_get_capture_id(), 3) == "DONE"
            )
            assert self.c_WaitDone(svc, manifest.m_get_capture_id(), 3) == "DONE"
            folder = tmp_path / manifest.m_get_capture_id()
            _, raw_back = wavfile.read(folder / "raw.wav")
            _, gate_back = wavfile.read(folder / "gate.wav")
            assert np.array_equal(raw_back, raw) and np.array_equal(gate_back, gate)
            assert not (folder / "output.wav").exists()
            doc = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
            assert doc["state"] == "DONE" and doc["frames_written"] == {"raw": 1000, "gate": 1000}
            assert doc["context"] == {"a": 1} and doc["sample_rate"] == 1000
            assert doc["warning"] == DiagnosticsConstants.TELEMETRY_RISK_NOTICE
            assert not svc.m_is_armed()
            assert [m.m_get_capture_id() for m in svc.m_list_captures()] == [
                manifest.m_get_capture_id()
            ]
            svc.m_stop()
        except Exception:
            raise
        finally:
            pass

    def test_validation_single_flight_and_timeout(self, tmp_path: Path) -> None:
        """Bad requests are rejected, a second request is refused, a silent engine times out."""
        try:
            svc = DebugSampleCaptureService(tmp_path, Float32WavFileWriter.s_Write)
            ok_taps = ["raw"]
            assert svc.m_request_capture(["nope"], 2.0, "x", KNOWN, 1000, {}).m_is_err()
            assert svc.m_request_capture([], 2.0, "x", KNOWN, 1000, {}).m_is_err()
            assert svc.m_request_capture(ok_taps, 0.5, "x", KNOWN, 1000, {}).m_is_err()
            too_long = DiagnosticsConstants.CAPTURE_MAX_SECONDS + 1.0
            assert svc.m_request_capture(ok_taps, too_long, "x", KNOWN, 1000, {}).m_is_err()
            nine = ["raw", "input", "gate", "output", "a", "b", "c", "d", "e"]
            wide = KNOWN | set(nine)
            assert svc.m_request_capture(nine, 2.0, "x", wide, 1000, {}).m_is_err()
            assert svc.m_request_capture(ok_taps, 2.0, "x", KNOWN, 1000, {}).m_is_ok()
            assert svc.m_request_capture(ok_taps, 2.0, "y", KNOWN, 1000, {}).m_is_err()
            svc.m_stop()

            quick = DebugSampleCaptureService(
                tmp_path / "quick",
                Float32WavFileWriter.s_Write,
                min_seconds=0.1,
                margin_s=0.1,
                poll_s=0.01,
            )
            assert quick.m_start()
            manifest = quick.m_request_capture(ok_taps, 0.1, "idle", KNOWN, 1000, {}).m_get_data()
            assert manifest is not None
            assert self.c_WaitDone(quick, manifest.m_get_capture_id(), 3) == "FAILED"
            assert quick.m_get_capture(manifest.m_get_capture_id()).m_get_data() is not None
            failed = quick.m_get_capture(manifest.m_get_capture_id()).m_get_data()
            assert failed is not None and failed.m_get_state() == SampleCaptureState.FAILED
            assert "timed out" in failed.m_to_dict()["error"]
            quick.m_stop()
        except Exception:
            raise
        finally:
            pass

    def test_unfinished_capture_keeps_the_audio_collected(self, tmp_path: Path) -> None:
        """A missed deadline and a rate change write the partial audio and mark it incomplete."""
        try:
            rate = [1000]
            svc = DebugSampleCaptureService(
                tmp_path, Float32WavFileWriter.s_Write, min_seconds=0.1, margin_s=0.0
            )
            svc.m_set_providers(None, None, lambda: rate[0])
            for label, seconds, reason in (("late", 0.1, "timed out"), ("rate", 60.0, "rate")):
                rate[0] = 1000
                res = svc.m_request_capture(["raw", "gate"], seconds, label, KNOWN, 1000, {})
                manifest = res.m_get_data()
                assert manifest is not None
                svc.m_offer("raw", np.ones(int(seconds * 1000), dtype=np.float32))
                svc.m_offer("gate", np.ones(40, dtype=np.float32))
                if reason == "rate":
                    rate[0] = 2000
                else:
                    time.sleep(seconds * 2)
                svc.m_poll_once()
                assert manifest.m_get_state() == SampleCaptureState.FAILED
                assert reason in manifest.m_to_dict()["error"]
                folder = tmp_path / manifest.m_get_capture_id()
                doc = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
                assert doc["incomplete"] and doc["frames_written"]["gate"] == 40
                assert wavfile.read(folder / "gate.wav")[1].shape[0] == 40
                assert wavfile.read(folder / "raw.wav")[1].shape[0] == int(seconds * 1000)
        except Exception:
            raise
        finally:
            pass

    def test_manifest_file_is_written_before_done_is_published(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A poller that reads DONE finds manifest.json on disk."""
        try:
            seen: list[bool] = []
            original = DebugSampleManifest.m_set_state

            def spy(
                manifest: DebugSampleManifest, state: SampleCaptureState, error: str = ""
            ) -> bool:
                """Record whether the file exists at the moment DONE is published."""
                if state == SampleCaptureState.DONE:
                    path = tmp_path / manifest.m_get_capture_id() / "manifest.json"
                    seen.append(path.is_file())
                return original(manifest, state, error)

            svc = DebugSampleCaptureService(tmp_path, Float32WavFileWriter.s_Write)
            assert svc.m_request_capture(["raw"], 1.0, "order", KNOWN, 1000, {}).m_is_ok()
            monkeypatch.setattr(DebugSampleManifest, "m_set_state", spy)
            svc.m_offer("raw", np.zeros(1000, dtype=np.float32))
            assert svc.m_poll_once()
            assert seen == [True]
        except Exception:
            raise
        finally:
            pass

    def test_failed_manifest_write_still_enforces_retention(self, tmp_path: Path) -> None:
        """When manifest.json cannot be written, old captures are still deleted over the cap."""
        try:
            old = tmp_path / "00000000-000000-old"
            old.mkdir()
            (old / "raw.wav").write_bytes(bytes(1000))
            svc = DebugSampleCaptureService(
                tmp_path, Float32WavFileWriter.s_Write, retention_bytes=100
            )
            res = svc.m_request_capture(["raw"], 1.0, "blocked", KNOWN, 1000, {})
            manifest = res.m_get_data()
            assert manifest is not None
            (tmp_path / manifest.m_get_capture_id() / "manifest.json").mkdir(parents=True)
            svc.m_offer("raw", np.zeros(1000, dtype=np.float32))
            assert not svc.m_poll_once()
            assert manifest.m_get_state() == SampleCaptureState.FAILED
            assert not old.exists()
        except Exception:
            raise
        finally:
            pass

    def test_manifest_is_written_whole_or_not_at_all(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A write that cannot finish leaves no manifest.json behind."""
        try:

            def refuse(source: Path, target: Path) -> bool:
                """Fail the step that puts the finished file in place."""
                raise OSError(f"cannot replace {target} with {source}")

            svc = DebugSampleCaptureService(tmp_path, Float32WavFileWriter.s_Write)
            res = svc.m_request_capture(["raw"], 1.0, "torn", KNOWN, 1000, {})
            manifest = res.m_get_data()
            assert manifest is not None
            monkeypatch.setattr(AtomicFileWriter, "s_Replace", refuse)
            svc.m_offer("raw", np.zeros(1000, dtype=np.float32))
            assert not svc.m_poll_once()
            assert manifest.m_get_state() == SampleCaptureState.FAILED
            assert not (tmp_path / manifest.m_get_capture_id() / "manifest.json").exists()
        except Exception:
            raise
        finally:
            pass

    def test_retention_counts_only_what_is_gone(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A folder that could not be deleted does not count as freed."""
        try:
            (tmp_path / "a").mkdir()
            (tmp_path / "a" / "raw.wav").write_bytes(bytes(1000))
            monkeypatch.setattr(shutil, "rmtree", lambda *_args, **_kwargs: None)
            assert DebugRetentionPolicy.s_Enforce(tmp_path, 100, None).m_get_data() == 0
        except Exception:
            raise
        finally:
            pass

    def test_api_stays_responsive_while_files_are_written(self, tmp_path: Path) -> None:
        """Listing and lookup answer while a WAV write is still in progress."""
        release = threading.Event()
        try:
            started = threading.Event()

            def slow_writer(path: Path, samples: np.ndarray, rate: int) -> ServiceResult[int]:
                """Hold the WAV writing back until the test lets it go."""
                started.set()
                release.wait(30.0)
                return Float32WavFileWriter.s_Write(path, samples, rate)

            svc = DebugSampleCaptureService(tmp_path, slow_writer)
            assert svc.m_start()
            manifest = svc.m_request_capture(["raw"], 1.0, "slow", KNOWN, 1000, {}).m_get_data()
            assert manifest is not None
            svc.m_offer("raw", np.zeros(1000, dtype=np.float32))
            assert started.wait(10.0)
            assert svc.m_get_capture(manifest.m_get_capture_id()).m_is_ok()
            assert len(svc.m_list_captures()) == 1
            assert svc.m_request_capture(["raw"], 1.0, "again", KNOWN, 1000, {}).m_is_err()
            assert manifest.m_get_state() == SampleCaptureState.WRITING
            release.set()
            assert self.c_WaitDone(svc, manifest.m_get_capture_id(), 10) == "DONE"
            svc.m_stop()
        except Exception:
            raise
        finally:
            release.set()

    def test_log_excerpt_includes_preroll_and_completion_is_logged(self, tmp_path: Path) -> None:
        """The log window starts 30 s before the request and the finished capture is logged."""
        try:
            RuntimeLog.s_Configure(True, tmp_path / "logs", flush_interval_s=300.0)
            windows: list[tuple[int, int]] = []

            def log_window(start_ns: int, end_ns: int) -> list[str]:
                """Record the requested nanosecond log window and return a stub entry."""
                windows.append((start_ns, end_ns))
                return ["entry"]

            svc = DebugSampleCaptureService(tmp_path / "s", Float32WavFileWriter.s_Write)
            svc.m_set_providers(None, log_window)
            assert svc.m_start()
            manifest = svc.m_request_capture(["raw"], 1.0, "pre", KNOWN, 1000, {}).m_get_data()
            assert manifest is not None
            svc.m_offer("raw", np.zeros(1000, dtype=np.float32))
            assert self.c_WaitDone(svc, manifest.m_get_capture_id(), 3) == "DONE"
            start, end = windows[0]
            assert 29.0 < (end - start) / 1e9 < 40.0
            RuntimeLog.s_Flush()
            text = "".join(p.read_text(encoding="utf-8") for p in (tmp_path / "logs").glob("run-*"))
            assert f"capture DONE: {manifest.m_get_capture_id()}" in text
            svc.m_stop()
        except Exception:
            raise
        finally:
            RuntimeLog.s_Shutdown()

    def test_a_failed_wav_is_kept_and_read_back_after_a_restart(self, tmp_path: Path) -> None:
        """The second tap cannot be written; a later service on the folder reports all of it."""
        try:

            def refuse_gate(path: Path, samples: np.ndarray, rate: int) -> ServiceResult[int]:
                """Write every tap but the gate."""
                if path.stem == "gate":
                    return ServiceResult.s_Err("disk full")
                return Float32WavFileWriter.s_Write(path, samples, rate)

            first = DebugSampleCaptureService(tmp_path, refuse_gate)
            res = first.m_request_capture(["raw", "gate"], 1.0, "full", KNOWN, 1000, {})
            manifest = res.m_get_data()
            assert manifest is not None
            first.m_offer("raw", np.zeros(1000, dtype=np.float32))
            first.m_offer("gate", np.zeros(1000, dtype=np.float32))
            assert not first.m_poll_once()
            assert manifest.m_get_state() == SampleCaptureState.FAILED

            later = DebugSampleCaptureService(tmp_path, Float32WavFileWriter.s_Write)
            [listed] = later.m_list_captures()
            stored = later.m_get_capture(manifest.m_get_capture_id()).m_get_data()
            assert stored is not None
            for found in (listed, stored):
                assert found.m_get_capture_id() == manifest.m_get_capture_id()
                assert found.m_get_state() == SampleCaptureState.FAILED
                assert found.m_to_dict()["error"] == "gate: disk full"
                assert found.m_to_dict()["frames_written"] == {"raw": 1000}
        except Exception:
            raise
        finally:
            pass

    def test_a_capture_id_cannot_leave_the_samples_folder(self, tmp_path: Path) -> None:
        """An id with other characters than a capture id has is refused before any file is read."""
        try:
            (tmp_path / "outside").mkdir()
            document = json.dumps({"capture_id": "outside", "state": "DONE"})
            (tmp_path / "outside" / "manifest.json").write_text(document, encoding="utf-8")
            svc = DebugSampleCaptureService(tmp_path / "samples", Float32WavFileWriter.s_Write)
            for capture_id in ("../outside", "..\\outside", "a/b", "a b", "", ".", "..", "..."):
                res = svc.m_get_capture(capture_id)
                assert res.m_is_err(), capture_id
                assert res.m_get_code() == StatusCode.INVALID_PARAMETER, capture_id
        except Exception:
            raise
        finally:
            pass
