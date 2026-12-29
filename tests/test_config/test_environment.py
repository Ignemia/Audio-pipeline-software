"""Unit tests for RuntimeEnvironmentPolicy, --test-env CLI flags, and catalog gating."""

from pathlib import Path

import pytest

from src.api.environment_report import EnvironmentReport
from src.app import (
    AppLaunchOptions,
    ApplicationLauncher,
    CliArgumentParserService,
    DefaultPipelineCatalog,
)
from src.audio import DeviceDiscoveryService, LoopbackReferenceService, RecorderConstants, TrackKind
from src.config import (
    DefaultDocumentSource,
    EnvironmentConstants,
    EnvironmentJsonKeys,
    RuntimeEnvironmentMode,
    RuntimeEnvironmentPolicy,
)
from src.dsp_core import NodeImplementationStatus
from src.dsp_graph import AudioGraphService, AuditionSelection, GraphEdge
from src.dsp_nodes.passthrough import PassthroughAudioNode
from tests.support.mock_audio_backend_provider import MockAudioBackendProvider
from tests.support.mock_audio_stream_factory import MockAudioStreamFactory
from tests.support.mock_loopback_factory import MockLoopbackFactory


class TestRuntimeEnvironmentPolicy:
    """Verifies implemented-only node gating, edge validation, and CLI isolation."""

    @staticmethod
    def s_BuildMixedGraph() -> AudioGraphService:
        """Build small graph mixing implemented and stubbed nodes."""
        try:
            graph = AudioGraphService()
            graph.m_register_node(
                PassthroughAudioNode(
                    "input",
                    "Mic Input",
                    implementation_status=NodeImplementationStatus.IMPLEMENTED,
                )
            )
            graph.m_register_node(
                PassthroughAudioNode(
                    "gate",
                    "Noise Gate",
                    implementation_status=NodeImplementationStatus.PASSTHROUGH_STUB,
                )
            )
            graph.m_register_node(
                PassthroughAudioNode(
                    "output",
                    "Virtual Output",
                    implementation_status=NodeImplementationStatus.IMPLEMENTED,
                )
            )
            return graph
        except Exception:
            raise
        finally:
            pass

    def test_full_workstation_blocks_stubs_and_allows_implemented(self) -> None:
        """Verify FULL_WORKSTATION refuses stubbed nodes, edges, and audition targets."""
        try:
            graph = self.s_BuildMixedGraph()
            policy = RuntimeEnvironmentPolicy(mode=RuntimeEnvironmentMode.FULL_WORKSTATION)
            assert policy.m_is_implemented_only() is False
            assert policy.m_validate_node_id("input", graph).m_is_ok()
            assert policy.m_validate_node_id("gate", graph).m_is_err()
            assert policy.m_validate_edges([GraphEdge("input", "gate")], graph).m_is_err()
            assert policy.m_validate_audition_ids(["gate"], graph).m_is_err()
            # An id nobody knows is not "locked": the caller answers "not found" for it.
            assert policy.m_validate_node_id("ghost", graph).m_is_ok()
        except Exception:
            raise
        finally:
            pass

    def test_implemented_only_blocks_stub_nodes_edges_and_audition(self) -> None:
        """Verify IMPLEMENTED_ONLY blocks stubbed nodes across validation paths."""
        try:
            graph = self.s_BuildMixedGraph()
            policy = RuntimeEnvironmentPolicy(mode=RuntimeEnvironmentMode.IMPLEMENTED_ONLY)
            assert policy.m_is_implemented_only() is True
            assert policy.m_validate_node_id("input", graph).m_is_ok()
            assert policy.m_validate_node_id("output", graph).m_is_ok()

            gate_res = policy.m_validate_node_id("gate", graph)
            assert gate_res.m_is_err()

            edge_err = policy.m_validate_edges([GraphEdge("input", "gate")], graph)
            assert edge_err.m_is_err()

            edge_ok = policy.m_validate_edges([GraphEdge("input", "output")], graph)
            assert edge_ok.m_is_ok()

            aud_err = policy.m_validate_audition_ids(["gate"], graph)
            assert aud_err.m_is_err()

            aud_ok = policy.m_validate_audition_ids(["input"], graph)
            assert aud_ok.m_is_ok()

            # An unknown id is reported as unknown, not as a node that is still to be built.
            ghost = policy.m_validate_node_id("ghost", graph)
            assert ghost.m_get_message() == EnvironmentConstants.MSG_NODE_UNKNOWN.format(
                node_id="ghost"
            )
            assert gate_res.m_get_message().startswith(EnvironmentConstants.MSG_NODE_LOCKED_PREFIX)
        except Exception:
            raise
        finally:
            pass

    def test_auto_chains_implemented_nodes_progressively(self) -> None:
        """Verify default edge builder links implemented nodes sequentially."""
        try:
            baseline_edges = DefaultDocumentSource.s_BuildDefaultEdges(
                ("input", "output"), "input", "output"
            )
            assert [(e.m_source_id, e.m_target_id) for e in baseline_edges] == [
                ("input", "output")
            ]

            progressed_edges = DefaultDocumentSource.s_BuildDefaultEdges(
                ("input", "hpf", "gate", "output"),
                "input",
                "output",
            )
            assert [(e.m_source_id, e.m_target_id) for e in progressed_edges] == [
                ("input", "hpf"),
                ("hpf", "gate"),
                ("gate", "output"),
            ]
        except Exception:
            raise
        finally:
            pass

    def test_catalog_build_graph_baseline_and_cli_flags(self) -> None:
        """Verify CLI environment flags and implemented-only catalog filtering."""
        try:
            policy = RuntimeEnvironmentPolicy(mode=RuntimeEnvironmentMode.IMPLEMENTED_ONLY)
            assert DefaultPipelineCatalog.s_RegisterCatalog(policy)
            graph = DefaultPipelineCatalog.s_BuildGraph(policy)
            registered_ids = [n.m_get_node_id() for n in graph.m_get_all_nodes()]
            assert registered_ids == [
                "input",
                "gate",
                "aec",
                "hpf",
                "speech_gate",
                "denoise",
                "eq",
                "limiter",
                "comp",
                "output",
            ]
            assert [(e.m_source_id, e.m_target_id) for e in graph.m_get_edges()] == [
                ("input", "gate"),
                ("gate", "aec"),
                ("aec", "hpf"),
                ("hpf", "speech_gate"),
                ("speech_gate", "eq"),
                ("eq", "limiter"),
                ("limiter", "comp"),
                ("comp", "output"),
            ]

            payload = EnvironmentReport.s_Describe(policy, graph)
            assert payload[EnvironmentJsonKeys.IMPLEMENTED_ONLY] is True
            assert payload[EnvironmentJsonKeys.IMPLEMENTED_NODES] == [
                "input",
                "gate",
                "aec",
                "hpf",
                "speech_gate",
                "denoise",
                "eq",
                "limiter",
                "comp",
                "output",
            ]
            locked = payload[EnvironmentJsonKeys.LOCKED_NODES]
            assert isinstance(locked, list)
            assert "hpf" not in locked
            assert "eq" not in locked
            assert "comp" not in locked
            assert "limiter" not in locked

            for flag in (
                EnvironmentConstants.CLI_FLAG_TEST_ENV,
                EnvironmentConstants.CLI_FLAG_IMPLEMENTED_ONLY,
            ):
                parsed = CliArgumentParserService.s_ParseArguments([flag, "--no-persist"])
                assert parsed.m_is_ok()
                opts = parsed.m_get_data()
                assert opts is not None
                assert opts.m_is_test_env() is True
                assert opts.m_environment_mode == RuntimeEnvironmentMode.IMPLEMENTED_ONLY

            default_parsed = CliArgumentParserService.s_ParseArguments(["--no-persist"])
            assert default_parsed.m_is_ok()
            default_opts = default_parsed.m_get_data()
            assert default_opts is not None
            assert default_opts.m_is_test_env() is False
            assert (
                default_opts.m_environment_mode == RuntimeEnvironmentMode.FULL_WORKSTATION
            )
        except Exception:
            raise
        finally:
            pass

    def test_application_launcher_isolates_test_env_paths(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Verify test-env mode isolates recording directories cleanly."""
        try:
            recordings = tmp_path / "recordings"  # an absolute folder replaces the one of the app
            monkeypatch.setattr(RecorderConstants, "RECORDINGS_REL_DIR", str(recordings))
            opts = AppLaunchOptions(
                m_config_dir=tmp_path / "custom_test_cfg",
                m_is_no_persist=False,
                m_environment_mode=RuntimeEnvironmentMode.IMPLEMENTED_ONLY,
            )
            launcher = ApplicationLauncher(
                options=opts,
                discovery=DeviceDiscoveryService(backend=MockAudioBackendProvider()),
                stream_factory=MockAudioStreamFactory(),
                loopback_service=LoopbackReferenceService(factory=MockLoopbackFactory()),
            )
            edges = launcher.m_get_graph().m_get_edges()
            links = {(edge.m_source_id, edge.m_target_id) for edge in edges}
            assert ("speech_gate", "eq") in links  # the test environment leaves AI Denoise out
            recorder = launcher.m_recorder
            recording_id = str(recorder.m_start_recording(AuditionSelection()).m_get_data())
            assert recorder.m_stop_recording().m_is_ok()
            raw_track = recorder.m_get_library().m_get_audio_file_path(
                recording_id, TrackKind.RAW_INPUT
            )
            test_folder = recordings / EnvironmentConstants.TEST_ENV_RECORDINGS_SUBDIR
            assert Path(str(raw_track.m_get_data())).parent == test_folder
            launcher.m_stop()
        except Exception:
            raise
        finally:
            pass
