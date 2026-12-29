"""Unit and integration tests for PipelineStateStoreService and SettingsRuntimeHydrator."""

import json
from pathlib import Path

import pytest

from src.app import DefaultPipelineCatalog
from src.audio import (
    AudioEngineConfig,
    AudioEngineService,
    BrowserAudioStreamService,
    BufferSizePreset,
    DeviceDiscoveryService,
    DualTrackRecorderService,
)
from src.config import (
    DefaultSettingsFactory,
    InMemorySettingsRepository,
    LocalJsonSettingsRepository,
    PipelineStateStoreService,
    SettingsDocumentEditor,
    SettingsJsonKeys,
    SettingsRuntimeHydrator,
    SettingsSaving,
    SettingsSchemaConstants,
    StateStoreConstants,
    StateStoreJsonKeys,
    StorageOrigin,
    UiWindowSettings,
    UserSettingsDocument,
)
from src.config.debounced_flush_timer import debounced_flush_timer
from src.dsp_core import NodeConfigMode
from src.dsp_graph import AudioPipelineService, AuditionSelection, GraphEdge
from src.visualizer import TelemetryCollectorService
from tests.support.manual_timer import ManualTimer
from tests.support.mock_audio_backend_provider import MockAudioBackendProvider
from tests.support.mock_audio_stream_factory import MockAudioStreamFactory
from tests.support.parsed_document import ParsedDocument
from tests.support.sync_status_probe import SyncStatusProbe


class TestStateStoreAndHydrator:
    """Verifies mode inheritance, debounced saves, timer races, healing, and 4-tier mic match."""

    def test_global_vs_local_mode_propagation_and_preset_clearing(self, tmp_path: Path) -> None:
        """Verify global app_mode propagation, local overrides, preset clear, and disk reload."""
        try:
            repo = LocalJsonSettingsRepository(config_dir=tmp_path)
            store = PipelineStateStoreService(repository=repo, debounce_sec=0.05)
            assert store.m_initialize().m_is_ok()

            res = store.m_update_document(
                lambda document: SettingsDocumentEditor.s_ChangeGlobal(
                    document,
                    {
                        SettingsJsonKeys.APP_MODE: "adv",
                        SettingsJsonKeys.GAME_WARNING: False,
                        SettingsJsonKeys.BUFFER_SIZE: 64,
                    },
                )
            )
            assert res.m_is_ok()
            snap1 = store.m_get_document_snapshot()
            assert not snap1.m_get_global_settings().m_is_game_warning_enabled()
            for node_model in snap1.m_get_nodes().values():
                assert node_model.m_get_mode() == NodeConfigMode.ADVANCED

            gate_res = store.m_update_document(
                lambda document: SettingsDocumentEditor.s_ChangeNode(
                    document,
                    node_id="gate",
                    enabled=False,
                    mode=NodeConfigMode.BASIC,
                    params={"thresh": -35.5},
                    active_preset="close_noisy",
                )
            )
            assert gate_res.m_is_ok()
            assert (
                store.m_get_document_snapshot().m_get_nodes()["gate"].m_get_active_preset()
                == "close_noisy"
            )

            gate_clear = store.m_update_document(
                lambda document: SettingsDocumentEditor.s_ChangeNode(
                    document, node_id="gate", clear_active_preset=True
                )
            )
            assert gate_clear.m_is_ok()

            snap2 = store.m_get_document_snapshot()
            assert snap2.m_get_nodes()["gate"].m_get_mode() == NodeConfigMode.BASIC
            assert snap2.m_get_nodes()["gate"].m_is_enabled() is False
            assert snap2.m_get_nodes()["gate"].m_get_params()["thresh"] == -35.5
            assert snap2.m_get_nodes()["gate"].m_get_active_preset() is None
            assert snap2.m_get_nodes()["eq"].m_get_mode() == NodeConfigMode.ADVANCED

            store_reloaded = PipelineStateStoreService(
                repository=LocalJsonSettingsRepository(config_dir=tmp_path)
            )
            assert store_reloaded.m_initialize().m_is_ok()
            reloaded = store_reloaded.m_get_document_snapshot()
            assert (
                reloaded.m_get_global_settings().m_get_buffer_size()
                == BufferSizePreset.ULTRA_LOW
            )
            assert reloaded.m_get_nodes()["gate"].m_is_enabled() is False
            assert reloaded.m_get_nodes()["gate"].m_get_active_preset() is None
        except Exception:
            raise
        finally:
            pass

    def test_debounced_layout_coalescing_shutdown_and_stale_timer_guard(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """Verify debounce coalescing, reset timer cancel, and shutdown synchronous flush."""
        try:
            timers = ManualTimer.s_Install(monkeypatch, debounced_flush_timer)
            repo = LocalJsonSettingsRepository(config_dir=tmp_path)
            store = PipelineStateStoreService(repository=repo, debounce_sec=0.12)
            assert store.m_initialize().m_is_ok()
            initial_saves = SyncStatusProbe.s_SaveCount(store.m_get_sync_status())

            for step in range(20):
                res = store.m_update_document(
                    lambda document, step=step: SettingsDocumentEditor.s_ChangeLayout(
                        document, {"node-gate": {"x": 300.0 + step, "y": 110.0}}
                    ),
                    SettingsSaving.SOON,
                )
                assert res.m_is_ok()
            assert store.m_get_sync_status().m_is_dirty() is True
            assert SyncStatusProbe.s_SaveCount(store.m_get_sync_status()) == initial_saves

            assert len(timers) == 20
            assert all(timer.m_cancelled for timer in timers[:-1])
            assert timers[-1].m_fire() is True
            assert store.m_get_sync_status().m_is_dirty() is False
            assert SyncStatusProbe.s_SaveCount(store.m_get_sync_status()) == initial_saves + 1

            coalesced_check = PipelineStateStoreService(
                repository=LocalJsonSettingsRepository(config_dir=tmp_path)
            )
            assert coalesced_check.m_initialize().m_is_ok()
            assert (
                coalesced_check.m_get_document_snapshot()
                .m_get_node_positions()["node-gate"]
                .m_get_x()
                == 319.0
            )

            saves_before_reset = SyncStatusProbe.s_SaveCount(store.m_get_sync_status())
            assert store.m_update_document(
                lambda document: SettingsDocumentEditor.s_ChangeLayout(
                    document, ui={"window_width": 1400, "window_height": 820}
                ),
                SettingsSaving.SOON,
            ).m_is_ok()
            pending = timers[-1]
            assert store.m_reset_to_defaults().m_is_ok()
            assert pending.m_cancelled
            assert pending.m_fire() is False
            assert SyncStatusProbe.s_SaveCount(store.m_get_sync_status()) == saves_before_reset + 1

            assert store.m_update_document(
                lambda document: SettingsDocumentEditor.s_ChangeLayout(
                    document, ui={"window_width": 1600, "window_height": 900}
                ),
                SettingsSaving.SOON,
            ).m_is_ok()
            assert store.m_get_sync_status().m_is_dirty() is True
            assert store.m_shutdown().m_is_ok()
            assert store.m_get_sync_status().m_is_dirty() is False

            assert store.m_on_debounce_timer(expected_gen=0) is False

            reloaded = PipelineStateStoreService(
                repository=LocalJsonSettingsRepository(config_dir=tmp_path)
            )
            assert reloaded.m_initialize().m_is_ok()
            assert reloaded.m_get_document_snapshot().m_get_ui().m_get_width() == 1600
            assert (
                reloaded.m_get_document_snapshot().m_get_node_positions()["node-gate"].m_get_x()
                == 340.0
            )
            assert (
                reloaded.m_get_document_snapshot().m_get_node_positions()["node-aec"].m_get_x()
                == 623.0
            )
        except Exception:
            raise
        finally:
            pass

    def test_a_finished_document_is_stored_without_a_dictionary_round_trip(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A document that cannot be serialized must not turn into the factory settings."""
        try:
            repository = InMemorySettingsRepository()
            store = PipelineStateStoreService(repository=repository, debounce_sec=60.0)
            assert store.m_initialize().m_is_ok()
            edited = store.m_get_document_snapshot().m_with_updates(
                ui=UiWindowSettings(window_width=1400, window_height=820)
            )
            monkeypatch.setattr(edited, "m_to_dict", dict)

            stored = store.m_store_document(edited).m_get_data()

            assert stored is not None
            assert stored.m_get_ui().m_get_width() == 1400
            assert store.m_shutdown().m_is_ok()
        except Exception:
            raise
        finally:
            pass

    def test_a_replaced_timer_that_still_fires_saves_nothing(self) -> None:
        """Verify an old generation is refused while the store is open and has changes."""
        try:
            repository = InMemorySettingsRepository()
            store = PipelineStateStoreService(repository=repository, debounce_sec=60.0)
            assert store.m_initialize().m_is_ok()
            saves = SyncStatusProbe.s_SaveCount(store.m_get_sync_status())
            # starts generation 1, then replaces it with 2
            assert store.m_update_document(
                lambda document: SettingsDocumentEditor.s_ChangeLayout(
                    document, ui={"window_width": 1400, "window_height": 820}
                ),
                SettingsSaving.SOON,
            ).m_is_ok()
            assert store.m_update_document(
                lambda document: SettingsDocumentEditor.s_ChangeLayout(
                    document, ui={"window_width": 1600, "window_height": 900}
                ),
                SettingsSaving.SOON,
            ).m_is_ok()

            assert store.m_on_debounce_timer(expected_gen=1) is False
            assert store.m_get_sync_status().m_is_dirty() is True
            assert SyncStatusProbe.s_SaveCount(store.m_get_sync_status()) == saves

            assert store.m_on_debounce_timer(expected_gen=2) is True
            assert SyncStatusProbe.s_SaveCount(store.m_get_sync_status()) == saves + 1
            assert store.m_shutdown().m_is_ok()
        except Exception:
            raise
        finally:
            pass

    def test_v0_migration_and_backup_recovery_heal_primary_on_initialize(
        self,
        tmp_path: Path,
    ) -> None:
        """Verify V0 disk upgrade and backup self-healing on store initialization."""
        try:
            repo = LocalJsonSettingsRepository(config_dir=tmp_path)
            repo.m_get_settings_path().write_text(
                json.dumps({"schema_version": 0, "app_mode": "adv", "buffer_size": 64}),
                encoding="utf-8",
            )
            store = PipelineStateStoreService(repository=repo)
            init_res = store.m_initialize()
            assert init_res.m_is_ok()
            outcome = init_res.m_get_data()
            assert outcome is not None and outcome.m_was_migrated() is True
            on_disk = json.loads(repo.m_get_settings_path().read_text(encoding="utf-8"))
            assert (
                on_disk[SettingsJsonKeys.SCHEMA_VERSION]
                == SettingsSchemaConstants.CURRENT_SCHEMA_VERSION
            )

            assert store.m_update_document(
                lambda document: SettingsDocumentEditor.s_ChangeGlobal(
                    document, {SettingsJsonKeys.BUFFER_SIZE: 256}
                )
            ).m_is_ok()
            repo.m_get_settings_path().write_text("{broken", encoding="utf-8")
            healed_store = PipelineStateStoreService(repository=repo)
            healed_init = healed_store.m_initialize().m_get_data()
            assert healed_init is not None
            assert healed_init.m_get_origin() == StorageOrigin.DISK_BACKUP
            assert repo.m_get_settings_path().is_file()

            next_store = PipelineStateStoreService(repository=repo)
            next_init = next_store.m_initialize().m_get_data()
            assert next_init is not None
            assert next_init.m_get_origin() == StorageOrigin.DISK_PRIMARY
            assert next_init.m_get_warnings() == ()
        except Exception:
            raise
        finally:
            pass

    def test_runtime_hydrator_mic_matching_stale_index_guard_and_param_reset(
        self,
        tmp_path: Path,
    ) -> None:
        """Verify device matching, stale index guard, stale param wipe, and cycle fallback."""
        try:
            discovery = DeviceDiscoveryService(backend=MockAudioBackendProvider())
            discovery.m_scan_devices()
            graph = DefaultPipelineCatalog.s_BuildGraph()
            pipeline = AudioPipelineService(graph_service=graph)
            engine = AudioEngineService(
                pipeline=pipeline,
                telemetry=TelemetryCollectorService(),
                browser_stream=BrowserAudioStreamService(),
                recorder=DualTrackRecorderService(storage_dir=tmp_path, environment_mode=None),
                stream_factory=MockAudioStreamFactory(),
                config=AudioEngineConfig(m_monitor_enabled=True),
            )
            hydrator = SettingsRuntimeHydrator(discovery, graph, pipeline, engine)

            doc = DefaultSettingsFactory.s_CreateDefaultDocument()
            raw = doc.m_to_dict()
            raw_glob = raw[SettingsJsonKeys.GLOBAL]
            assert isinstance(raw_glob, dict)
            raw_glob[SettingsJsonKeys.INPUT_DEVICE_NAME] = "Legacy Headset Mic"
            raw_glob[SettingsJsonKeys.INPUT_DEVICE_INDEX] = 99
            raw_glob[SettingsJsonKeys.BUFFER_SIZE] = 256

            parsed_doc = ParsedDocument.s_Of(raw)

            hyd_res = hydrator.m_hydrate_runtime(parsed_doc, preserve_monitor=False)
            assert hyd_res.m_is_ok()
            hyd_data = hyd_res.m_get_data()
            assert hyd_data is not None
            assert hyd_data[StateStoreJsonKeys.RESOLVED_INPUT_INDEX] == 2
            assert engine.m_get_config().m_buffer_size == BufferSizePreset.BALANCED
            assert engine.m_get_config().m_monitor_enabled is False

            raw_unplugged = doc.m_to_dict()
            unp_glob = raw_unplugged[SettingsJsonKeys.GLOBAL]
            assert isinstance(unp_glob, dict)
            unp_glob[SettingsJsonKeys.INPUT_DEVICE_NAME] = "Unplugged Ghost Mic"
            unp_glob[SettingsJsonKeys.INPUT_DEVICE_INDEX] = 2
            unplugged_doc = ParsedDocument.s_Of(raw_unplugged)
            hyd_unplugged = hydrator.m_hydrate_runtime(unplugged_doc).m_get_data()
            assert hyd_unplugged is not None
            assert hyd_unplugged[StateStoreJsonKeys.RESOLVED_INPUT_INDEX] == 1
            warnings_unplugged = hyd_unplugged[StateStoreJsonKeys.WARNINGS]
            assert isinstance(warnings_unplugged, list) and len(warnings_unplugged) == 1

            eq_node = graph.m_get_node("eq").m_get_data()
            assert eq_node is not None
            eq_node.m_set_parameter("trim", -9.0)
            assert "trim" in eq_node.m_get_all_parameters()
            assert hydrator.m_hydrate_runtime(doc).m_is_ok()
            assert "trim" not in eq_node.m_get_all_parameters()

            cyclic_doc = UserSettingsDocument(
                schema_version=1,
                app_version="0.1.0",
                saved_at_iso=doc.m_get_saved_at_iso(),
                global_settings=doc.m_get_global_settings(),
                nodes=doc.m_get_nodes(),
                active_nodes=doc.m_get_active_nodes(),
                edges=[GraphEdge("gate", "eq"), GraphEdge("eq", "gate")],
                node_positions=doc.m_get_node_positions(),
                audition=AuditionSelection.s_FromNodeIds(["eq"]),
                ui=doc.m_get_ui(),
            )
            short_chain = [GraphEdge("input", "eq"), GraphEdge("eq", "output")]
            assert graph.m_replace_edges(short_chain).m_is_ok()
            hyd_cyc = hydrator.m_hydrate_runtime(cyclic_doc).m_get_data()
            assert hyd_cyc is not None
            warnings_cyc = hyd_cyc[StateStoreJsonKeys.WARNINGS]
            assert isinstance(warnings_cyc, list)
            assert any(
                str(line).startswith(StateStoreConstants.MSG_SAVED_GRAPH_REJECTED_PREFIX)
                for line in warnings_cyc
            )
            restored = [(e.m_source_id, e.m_target_id) for e in graph.m_get_edges()]
            assert sorted(restored) == sorted(DefaultSettingsFactory.DEFAULT_EDGE_CHAIN)
            assert graph.m_get_active_plan().m_has_complete_path is True
        except Exception:
            raise
        finally:
            pass

    def test_offline_hydrate_arms_loopback_without_spawning_com_stream(
        self,
        tmp_path: Path,
    ) -> None:
        """Verify offline AEC hydration arms loopback lazily without COM startup."""
        try:
            discovery = DeviceDiscoveryService(backend=MockAudioBackendProvider())
            discovery.m_scan_devices()
            graph = DefaultPipelineCatalog.s_BuildGraph()
            pipeline = AudioPipelineService(graph_service=graph)
            engine = AudioEngineService(
                pipeline=pipeline,
                telemetry=TelemetryCollectorService(),
                browser_stream=BrowserAudioStreamService(),
                recorder=DualTrackRecorderService(storage_dir=tmp_path, environment_mode=None),
                stream_factory=MockAudioStreamFactory(),
            )
            hydrator = SettingsRuntimeHydrator(discovery, graph, pipeline, engine)

            doc = DefaultSettingsFactory.s_CreateDefaultDocument()
            assert engine.m_is_running() is False
            assert hydrator.m_hydrate_runtime(doc).m_is_ok()
            assert engine.m_is_loopback_wanted() is True
            assert engine.m_get_loopback_service().m_is_enabled() is False

            raw_disabled = doc.m_to_dict()
            raw_nodes = raw_disabled[SettingsJsonKeys.NODES]
            assert isinstance(raw_nodes, dict)
            aec_entry = raw_nodes["aec"]
            assert isinstance(aec_entry, dict)
            aec_entry[SettingsJsonKeys.ENABLED] = False
            disabled_doc = ParsedDocument.s_Of(raw_disabled)
            assert hydrator.m_hydrate_runtime(disabled_doc).m_is_ok()
            assert engine.m_is_loopback_wanted() is False
            assert engine.m_get_loopback_service().m_is_enabled() is False
        except Exception:
            raise
        finally:
            pass

    def test_fresh_install_defaults_have_no_stub_mic_and_pick_physical_input(
        self,
        tmp_path: Path,
    ) -> None:
        """Fresh default settings must not stub 'Shure MV7' and must pick a non-virtual mic."""
        try:
            doc = DefaultSettingsFactory.s_CreateDefaultDocument()
            input_node_cfg = doc.m_get_nodes()["input"]
            assert input_node_cfg.m_get_params()["dev"] == ""
            assert doc.m_get_global_settings().m_get_input_device_name() == ""

            backend = MockAudioBackendProvider()
            backend.m_host_apis = [
                {"name": "Windows WASAPI", "default_input_device": 0, "default_output_device": -1},
            ]
            backend.m_devices = [
                {
                    "name": "CABLE Output (VB-Audio Virtual Cable)",
                    "hostapi": 0,
                    "max_input_channels": 2,
                    "max_output_channels": 0,
                    "default_samplerate": 48000.0,
                },
                {
                    "name": "Line 1/2 (M-Audio M-Track Solo and Duo)",
                    "hostapi": 0,
                    "max_input_channels": 2,
                    "max_output_channels": 0,
                    "default_samplerate": 48000.0,
                },
            ]
            backend.m_default_indices = (0, -1)
            discovery = DeviceDiscoveryService(backend=backend)
            discovery.m_scan_devices()
            graph = DefaultPipelineCatalog.s_BuildGraph()
            pipeline = AudioPipelineService(graph_service=graph)
            engine = AudioEngineService(
                pipeline=pipeline,
                telemetry=TelemetryCollectorService(),
                browser_stream=BrowserAudioStreamService(),
                recorder=DualTrackRecorderService(storage_dir=tmp_path, environment_mode=None),
                stream_factory=MockAudioStreamFactory(),
            )
            hydrator = SettingsRuntimeHydrator(discovery, graph, pipeline, engine)

            hyd_res = hydrator.m_hydrate_runtime(doc)
            assert hyd_res.m_is_ok()
            hyd_data = hyd_res.m_get_data()
            assert hyd_data is not None
            assert hyd_data[StateStoreJsonKeys.RESOLVED_INPUT_INDEX] == 1
            in_node = graph.m_get_node("input").m_get_data()
            assert in_node is not None
            assert (
                in_node.m_parameters["dev"]
                == "Line 1/2 (M-Audio M-Track Solo and Duo)"
            )
        except Exception:
            raise
        finally:
            pass
