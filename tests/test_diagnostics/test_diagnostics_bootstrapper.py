"""Unit tests for DiagnosticsBootstrapper (wiring of log, DSP sink and engine probe)."""

import importlib.metadata
import json
import threading
import time
from pathlib import Path

import numpy as np
import pytest

from src.api import ApiRouter, HostOriginGuard, HttpMethod
from src.app import AppLaunchOptions, DiagnosticsBootstrapper
from src.diagnostics import DiagnosticsConstants, RuntimeLog, TelemetryTraceRecorder
from src.dsp_core import DspLog, DspLogSeverity, ServiceResult
from src.dsp_graph import AudioGraphService, AudioPipelineService, GraphEdge
from tests.support.dummy_gain_node import DummyGainNode
from tests.support.fake_engine_status_view import FakeEngineStatusView
from tests.support.fake_telemetry_source import FakeTelemetrySource


class TestDiagnosticsBootstrapper:
    """T-4003-03 and wiring: a clean run without flags creates nothing on disk."""

    def test_no_flags_creates_nothing_on_a_clean_run(self, tmp_path: Path) -> None:
        """Without flags: log configured (dev off), no debug directory, no extra threads."""
        try:
            boot = DiagnosticsBootstrapper(AppLaunchOptions(), tmp_path, {})
            assert boot.m_configure().m_is_ok()
            assert RuntimeLog.s_GetStatusDict()["dev_mode"] is False
            assert DspLog.s_IsEnabled(DspLogSeverity.ERROR)
            assert not DspLog.s_IsEnabled(DspLogSeverity.INFO)
            assert boot.m_attach_engine(FakeEngineStatusView())
            assert boot.m_start()
            names = [t.name for t in threading.enumerate()]
            assert not any("Telemetry" in n and "Trace" in n for n in names)
            RuntimeLog.s_Info("filtered out without --dev")
            assert boot.m_stop()
            assert not (tmp_path / DiagnosticsConstants.DEFAULT_DIR_NAME).exists()
            assert not RuntimeLog.s_Error("disabled after shutdown")
        except Exception:
            raise
        finally:
            RuntimeLog.s_Shutdown()
            DspLog.s_InstallSink(None)

    def test_dev_flag_enables_info_and_uses_debug_dir_override(self, tmp_path: Path) -> None:
        """--dev keeps INFO; --debug-dir moves the log; the final push happens in m_stop."""
        try:
            target = tmp_path / "custom"
            options = AppLaunchOptions(m_is_dev_mode=True, m_debug_dir=target)
            boot = DiagnosticsBootstrapper(options, tmp_path, {})
            assert boot.m_configure().m_is_ok()
            assert boot.m_start()
            assert RuntimeLog.s_Info("dev entry")
            assert boot.m_stop()
            logs = list((target / DiagnosticsConstants.LOGS_SUBDIR).glob("run-*.log"))
            assert logs and "dev entry" in logs[0].read_text(encoding="utf-8")
            boot_text = logs[0].read_text(encoding="utf-8")
            assert "boot" in boot_text and "libraries=" in boot_text and "numpy" in boot_text
        except Exception:
            raise
        finally:
            RuntimeLog.s_Shutdown()
            DspLog.s_InstallSink(None)

    def test_telemetry_flag_prints_risk_banner_and_registers_capture_routes(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """--telemetry: banner on stderr, log entry, trace/capture threads, tap sink, routes."""
        try:
            graph = AudioGraphService()
            graph.m_register_node(DummyGainNode("input", "In", 1.0))
            graph.m_register_node(DummyGainNode("output", "Out", 1.0))
            graph.m_replace_edges([GraphEdge("input", "output")])
            pipeline = AudioPipelineService(graph_service=graph, sample_rate=48000, buffer_size=64)
            options = AppLaunchOptions(m_is_telemetry_trace=True, m_debug_dir=tmp_path / "probes")
            boot = DiagnosticsBootstrapper(options, tmp_path, {})
            assert boot.m_configure().m_is_ok()
            router = ApiRouter()
            attached = boot.m_attach_probes(
                FakeTelemetrySource(fresh=True),
                pipeline,
                lambda: {},
                lambda: 48000,
                router,
                HostOriginGuard.s_Build("127.0.0.1"),
            )
            assert attached
            err = capsys.readouterr().err
            assert DiagnosticsConstants.TELEMETRY_RISK_NOTICE in err
            assert "UNENCRYPTED" in err and "20 runs up to 2500 MB" in err
            paths = {r.m_get_template() for r in router.m_routes}
            assert any(p.endswith("/api/debug/samples") for p in paths)
            assert not any(p.endswith("/api/debug/mark") for p in paths)
            assert boot.m_start()
            names = [t.name for t in threading.enumerate()]
            assert "TelemetryTraceRecorder" in names and "DebugSampleCaptureWriter" in names
            assert boot.m_stop()
            logs = list((tmp_path / "probes" / DiagnosticsConstants.LOGS_SUBDIR).glob("run-*.log"))
            assert logs
            assert DiagnosticsConstants.TELEMETRY_RISK_NOTICE in logs[0].read_text(encoding="utf-8")
            assert (tmp_path / "probes" / DiagnosticsConstants.SAMPLES_SUBDIR).is_dir()
        except Exception:
            raise
        finally:
            RuntimeLog.s_Shutdown()
            DspLog.s_InstallSink(None)

    def test_a_start_removes_the_files_of_old_runs(self, tmp_path: Path) -> None:
        """Every run may leave 100 MB, so without a limit the disk fills up unnoticed."""
        try:
            boot = DiagnosticsBootstrapper(AppLaunchOptions(m_debug_dir=tmp_path), tmp_path, {})
            folders = [
                tmp_path / DiagnosticsConstants.LOGS_SUBDIR,
                tmp_path / DiagnosticsConstants.TELEMETRY_SUBDIR,
            ]
            for folder in folders:
                folder.mkdir()
                for second in range(30):
                    (folder / f"run-20250101-1000{second:02d}.log").write_text("x")
            assert boot.m_configure().m_is_ok() and boot.m_start()
            for folder in folders:
                left = sorted(path.name for path in folder.glob("run-20250101-*"))
                newest = [f"run-20250101-1000{second:02d}.log" for second in range(10, 30)]
                assert len(newest) == DiagnosticsConstants.RUNS_KEPT
                if folder.name == DiagnosticsConstants.LOGS_SUBDIR:
                    # The log of this run may take one of the places.
                    assert left in (newest, newest[1:])
                else:
                    assert left == newest
            assert boot.m_stop()
        except Exception:
            raise
        finally:
            RuntimeLog.s_Shutdown()
            DspLog.s_InstallSink(None)

    def test_telemetry_without_its_folder_is_reported_as_not_attached(
        self, tmp_path: Path
    ) -> None:
        """A probe folder that cannot be created must not count as set up."""
        try:
            blocked = tmp_path / "probes"
            blocked.write_text("a file stands where the folder should be", encoding="utf-8")
            options = AppLaunchOptions(m_is_telemetry_trace=True, m_debug_dir=blocked)
            boot = DiagnosticsBootstrapper(options, tmp_path, {})
            pipeline = AudioPipelineService(
                graph_service=AudioGraphService(), sample_rate=48000, buffer_size=64
            )
            assert not boot.m_attach_probes(
                FakeTelemetrySource(fresh=True), pipeline, dict, lambda: 48000, ApiRouter(), None
            )
        except Exception:
            raise
        finally:
            RuntimeLog.s_Shutdown()

    def test_a_capture_of_the_running_chain_finishes_with_log_lines(self, tmp_path: Path) -> None:
        """The wired route knows the chain's nodes, and its manifest carries the log window."""
        probes = tmp_path / "probes"
        options = AppLaunchOptions(
            m_is_dev_mode=True, m_is_telemetry_trace=True, m_debug_dir=probes
        )
        boot = DiagnosticsBootstrapper(options, tmp_path, {})
        try:
            graph = AudioGraphService()
            graph.m_register_node(DummyGainNode("input", "In", 1.0))
            graph.m_register_node(DummyGainNode("output", "Out", 1.0))
            graph.m_replace_edges([GraphEdge("input", "output")])
            pipeline = AudioPipelineService(graph_service=graph, sample_rate=48000, buffer_size=512)
            router = ApiRouter()
            assert boot.m_configure().m_is_ok()
            assert boot.m_attach_probes(
                FakeTelemetrySource(fresh=True), pipeline, dict, lambda: 48000, router, None
            )
            assert boot.m_start()
            wanted = {"taps": ["raw", "output"], "seconds": 1.0, "label": "wired"}
            status, body = router.m_dispatch(
                HttpMethod.POST, "/api/debug/samples", json.dumps(wanted).encode()
            )
            armed = body["data"]
            assert status == 200 and isinstance(armed, dict), body
            block = np.full(512, 0.25, np.float32)
            for _ in range(48000 // 512 + 1):
                pipeline.m_process_block(block)
            route = f"/api/debug/samples/{armed['capture_id']}"
            give_up = time.monotonic() + 30.0
            done: object = {}
            while time.monotonic() < give_up:
                done = router.m_dispatch(HttpMethod.GET, route)[1]["data"]
                assert isinstance(done, dict)
                if done["state"] in ("DONE", "FAILED"):
                    break
                time.sleep(0.01)
            assert isinstance(done, dict) and done["state"] == "DONE", done
            assert done["frames_written"] == {"raw": 48000, "output": 48000}
            assert any("capture armed" in line for line in done["log_excerpt"])
        except Exception:
            raise
        finally:
            boot.m_stop()
            RuntimeLog.s_Shutdown()
            DspLog.s_InstallSink(None)

    def test_without_flags_there_are_no_debug_routes(self, tmp_path: Path) -> None:
        """Attaching the probes of a plain run leaves /api/debug unknown."""
        boot = DiagnosticsBootstrapper(AppLaunchOptions(), tmp_path, {})
        try:
            pipeline = AudioPipelineService(
                graph_service=AudioGraphService(), sample_rate=48000, buffer_size=64
            )
            router = ApiRouter()
            assert boot.m_configure().m_is_ok()
            assert boot.m_attach_probes(
                FakeTelemetrySource(fresh=True), pipeline, dict, lambda: 48000, router, None
            )
            for method, route in (
                (HttpMethod.GET, "/api/debug/status"),
                (HttpMethod.GET, "/api/debug/samples"),
                (HttpMethod.POST, "/api/debug/samples"),
            ):
                assert router.m_dispatch(method, route)[0] == 404, route
        except Exception:
            raise
        finally:
            boot.m_stop()
            RuntimeLog.s_Shutdown()
            DspLog.s_InstallSink(None)

    def test_log_and_trace_of_one_run_share_their_time_stamp(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A second stamp would differ; run-X.log and run-X.jsonl are matched by name."""
        stamps = iter(("first", "second", "third"))
        monkeypatch.setattr(RuntimeLog, "s_MakeStamp", lambda: next(stamps))
        probes = tmp_path / "probes"
        options = AppLaunchOptions(m_is_telemetry_trace=True, m_debug_dir=probes)
        boot = DiagnosticsBootstrapper(options, tmp_path, {})
        try:
            pipeline = AudioPipelineService(
                graph_service=AudioGraphService(), sample_rate=48000, buffer_size=64
            )
            assert boot.m_configure().m_is_ok()
            assert boot.m_attach_probes(
                FakeTelemetrySource(fresh=True),
                pipeline,
                lambda: {},
                lambda: 48000,
                ApiRouter(),
                None,
            )
            assert boot.m_start()
            traces = probes / DiagnosticsConstants.TELEMETRY_SUBDIR
            give_up = time.monotonic() + 30.0
            while not list(traces.glob("*.jsonl")) and time.monotonic() < give_up:
                time.sleep(0.01)
            assert boot.m_stop()
            logs = probes / DiagnosticsConstants.LOGS_SUBDIR
            assert [p.name for p in logs.glob("run-*.log")] == ["run-first.log"]
            assert [p.name for p in traces.glob("*.jsonl")] == ["run-first.jsonl"]
        except Exception:
            raise
        finally:
            boot.m_stop()
            RuntimeLog.s_Shutdown()
            DspLog.s_InstallSink(None)

    @pytest.mark.parametrize(
        ("installed", "expected"),
        [
            ("onnxruntime-directml", {"onnxruntime-directml": "1.0"}),
            ("onnxruntime-windowsml", {"onnxruntime-windowsml": "1.0"}),
            ("", {"onnxruntime": "not installed"}),
        ],
    )
    def test_boot_entry_names_the_installed_onnxruntime(
        self, monkeypatch: pytest.MonkeyPatch, installed: str, expected: dict[str, str]
    ) -> None:
        """On Windows the models run from a package that is not called 'onnxruntime'."""

        def read_version(name: str) -> str:
            """Know the version of the one installed ONNX Runtime package and of the rest."""
            try:
                if name.startswith("onnxruntime") and name != installed:
                    raise importlib.metadata.PackageNotFoundError(name)
                return "1.0"
            except importlib.metadata.PackageNotFoundError:
                raise
            finally:
                pass

        try:
            monkeypatch.setattr(importlib.metadata, "version", read_version)
            versions = DiagnosticsBootstrapper.c_LibraryVersions()
            found = {k: v for k, v in versions.items() if k.startswith("onnxruntime")}
            assert found == expected
        except Exception:
            raise
        finally:
            pass

    def test_parts_that_do_not_start_are_logged(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A refused capture tap and a trace thread that does not start leave an error entry."""
        monkeypatch.setattr(AudioPipelineService, "m_add_tap_sink", lambda _self, _sink: False)
        monkeypatch.setattr(TelemetryTraceRecorder, "m_start", lambda _self: False)
        probes = tmp_path / "probes"
        options = AppLaunchOptions(m_is_telemetry_trace=True, m_debug_dir=probes)
        boot = DiagnosticsBootstrapper(options, tmp_path, {})
        try:
            pipeline = AudioPipelineService(
                graph_service=AudioGraphService(), sample_rate=48000, buffer_size=64
            )
            assert boot.m_configure().m_is_ok()
            assert boot.m_attach_probes(
                FakeTelemetrySource(fresh=True),
                pipeline,
                lambda: {},
                lambda: 48000,
                ApiRouter(),
                None,
            )
            assert boot.m_start()
            assert boot.m_stop()
            log = next((probes / DiagnosticsConstants.LOGS_SUBDIR).glob("run-*.log"))
            text = log.read_text(encoding="utf-8")
            assert "Did not start: the audio tap of the captures" in text
            assert "Did not start: the telemetry trace" in text
            assert "Did not start: the writer of audio captures" not in text
        except Exception:
            raise
        finally:
            boot.m_stop()
            RuntimeLog.s_Shutdown()
            DspLog.s_InstallSink(None)

    def test_parts_that_do_not_stop_are_named(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        """A hanging trace thread reaches the log; a log that cannot be written, the console."""
        probes = tmp_path / "probes"
        options = AppLaunchOptions(m_is_telemetry_trace=True, m_debug_dir=probes)
        boot = DiagnosticsBootstrapper(options, tmp_path, {})
        shut_down = RuntimeLog.s_Shutdown

        def shut_down_badly() -> ServiceResult[int]:
            """Close the log and report that the last lines were lost."""
            try:
                shut_down()
                return ServiceResult.s_Err("disk full")
            except Exception:
                raise
            finally:
                pass

        try:
            pipeline = AudioPipelineService(
                graph_service=AudioGraphService(), sample_rate=48000, buffer_size=64
            )
            assert boot.m_configure().m_is_ok()
            assert boot.m_attach_probes(
                FakeTelemetrySource(fresh=True), pipeline, dict, lambda: 48000, ApiRouter(), None
            )
            with monkeypatch.context() as patch:
                patch.setattr(TelemetryTraceRecorder, "m_stop", lambda _self: False)
                patch.setattr(RuntimeLog, "s_Shutdown", shut_down_badly)
                assert not boot.m_stop()
            log = next((probes / DiagnosticsConstants.LOGS_SUBDIR).glob("run-*.log"))
            text = log.read_text(encoding="utf-8")
            assert "Did not stop cleanly: the telemetry trace" in text
            assert text.count("Did not stop cleanly") == 1
            printed = capsys.readouterr().err
            assert "the writing of the runtime log (disk full)" in printed
            assert boot.m_stop()  # nothing is left, the audio tap neither
        except Exception:
            raise
        finally:
            shut_down()
            DspLog.s_InstallSink(None)

    def test_stopping_an_older_instance_keeps_the_newer_log_alive(self, tmp_path: Path) -> None:
        """Only the instance that installed the current log setup may tear it down."""
        try:
            one = AppLaunchOptions(m_debug_dir=tmp_path / "one")
            first = DiagnosticsBootstrapper(one, tmp_path, {})
            second = DiagnosticsBootstrapper(
                AppLaunchOptions(m_is_dev_mode=True, m_debug_dir=tmp_path / "two"), tmp_path, {}
            )
            assert first.m_configure().m_is_ok()
            assert second.m_configure().m_is_ok()
            assert second.m_start()
            assert first.m_stop()
            assert RuntimeLog.s_GetStatusDict()["configured"] is True
            assert RuntimeLog.s_Info("second instance still logs")
            assert DspLog.s_IsEnabled(DspLogSeverity.INFO)
            assert second.m_stop()
            assert not RuntimeLog.s_Info("now it is off")
        except Exception:
            raise
        finally:
            RuntimeLog.s_Shutdown()
            DspLog.s_InstallSink(None)
