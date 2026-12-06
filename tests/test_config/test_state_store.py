"""Unit and integration tests for PipelineStateStoreService and SettingsRuntimeHydrator."""

import json
import time
from pathlib import Path

from main import DefaultPipelineCatalog
from src.api.audio_stream import BrowserAudioStreamService
from src.audio.devices import DeviceDiscoveryService
from src.audio.engine import AudioEngineConfig, AudioEngineService, BufferSizePreset
from src.audio.recorder import DualTrackRecorderService
from src.config.schema import (
    DefaultSettingsFactory,
    HardwareTier,
    SettingsJsonKeys,
    SettingsSchemaConstants,
    UserSettingsDocument,
)
from src.config.state_store import (
    PipelineStateStoreService,
    SettingsRuntimeHydrator,
    StateStoreJsonKeys,
)
from src.config.storage import LocalJsonSettingsRepository, StorageOrigin
from src.dsp_core import NodeConfigMode
from src.dsp_graph import AudioPipelineService, AuditionSelection, GraphEdge
from src.visualizer.telemetry import TelemetryCollectorService
from tests.test_audio.test_devices import MockAudioBackendProvider
from tests.test_audio.test_engine import MockAudioStreamFactory


class TestStateStoreAndHydrator:
    """Verifies mode inheritance, debounced saves, timer races, healing, and 4-tier mic match."""

    def test_global_vs_local_mode_propagation_and_preset_clearing(self, tmp_path: Path) -> None:
        repo = LocalJsonSettingsRepository(config_dir=tmp_path)
        store = PipelineStateStoreService(repository=repo, debounce_sec=0.05)
        assert store.initialize().m_is_ok()

        # Global app_mode='adv' propagates to ALL nodes
        res = store.update_global_settings(
            {
                SettingsJsonKeys.APP_MODE: "adv",
                SettingsJsonKeys.HARDWARE_TIER: "budget",
                SettingsJsonKeys.BUFFER_SIZE: 64,
            },
            propagate_mode=True,
        )
        assert res.m_is_ok()
        snap1 = store.get_document_snapshot()
        assert snap1.get_global_settings().get_hardware_tier() == HardwareTier.BUDGET
        for node_model in snap1.get_nodes().values():
            assert node_model.get_mode() == NodeConfigMode.ADVANCED

        # Local mode override + preset set then explicit clear on 'gate' only
        gate_res = store.update_node_settings(
            node_id="gate",
            enabled=False,
            mode=NodeConfigMode.BASIC,
            params={"thresh": -35.5},
            active_preset="close_noisy",
        )
        assert gate_res.m_is_ok()
        assert store.get_document_snapshot().get_nodes()["gate"].get_active_preset() == (
            "close_noisy"
        )

        gate_clear = store.update_node_settings(node_id="gate", clear_active_preset=True)
        assert gate_clear.m_is_ok()

        snap2 = store.get_document_snapshot()
        assert snap2.get_nodes()["gate"].get_mode() == NodeConfigMode.BASIC
        assert snap2.get_nodes()["gate"].m_is_bypassed() is True
        assert snap2.get_nodes()["gate"].get_params()["thresh"] == -35.5
        assert snap2.get_nodes()["gate"].get_active_preset() is None
        assert snap2.get_nodes()["eq"].get_mode() == NodeConfigMode.ADVANCED

        # Reload from a brand new store instance on same directory
        store_reloaded = PipelineStateStoreService(
            repository=LocalJsonSettingsRepository(config_dir=tmp_path)
        )
        assert store_reloaded.initialize().m_is_ok()
        reloaded = store_reloaded.get_document_snapshot()
        assert reloaded.get_global_settings().get_buffer_size() == BufferSizePreset.ULTRA_LOW
        assert reloaded.get_nodes()["gate"].m_is_bypassed() is True
        assert reloaded.get_nodes()["gate"].get_active_preset() is None

    def test_debounced_layout_coalescing_shutdown_and_stale_timer_guard(
        self,
        tmp_path: Path,
    ) -> None:
        repo = LocalJsonSettingsRepository(config_dir=tmp_path)
        store = PipelineStateStoreService(repository=repo, debounce_sec=0.12)
        assert store.initialize().m_is_ok()
        initial_saves = store.get_sync_status().get_save_count()

        # 20 rapid node drag bursts should coalesce without synchronous writes yet
        for step in range(20):
            res = store.update_node_positions({"node-gate": {"x": 300.0 + step, "y": 110.0}})
            assert res.m_is_ok()
        assert store.get_sync_status().is_dirty() is True
        assert store.get_sync_status().get_save_count() == initial_saves

        # Wait past debounce interval -> single coalesced save executes
        deadline = time.monotonic() + 1.5
        while store.get_sync_status().is_dirty() and time.monotonic() < deadline:
            time.sleep(0.02)
        assert store.get_sync_status().is_dirty() is False
        assert store.get_sync_status().get_save_count() == initial_saves + 1

        coalesced_check = PipelineStateStoreService(
            repository=LocalJsonSettingsRepository(config_dir=tmp_path)
        )
        assert coalesced_check.initialize().m_is_ok()
        assert (
            coalesced_check.get_document_snapshot().get_node_positions()["node-gate"].get_x()
            == 319.0
        )

        # reset_to_defaults(persist=False) cancels timer so stale timer never writes later
        saves_before_reset = store.get_sync_status().get_save_count()
        assert store.update_ui_window(1400, 820).m_is_ok()
        assert store.reset_to_defaults(persist=False).m_is_ok()
        time.sleep(0.18)
        assert store.get_sync_status().get_save_count() == saves_before_reset

        # Window resize followed by immediate shutdown() flushes synchronously
        assert store.update_ui_window(1600, 900).m_is_ok()
        assert store.get_sync_status().is_dirty() is True
        assert store.shutdown().m_is_ok()
        assert store.get_sync_status().is_dirty() is False

        # Stale timer generation cannot write after shutdown
        assert store._on_debounce_timer(expected_gen=0) is False

        reloaded = PipelineStateStoreService(
            repository=LocalJsonSettingsRepository(config_dir=tmp_path)
        )
        assert reloaded.initialize().m_is_ok()
        assert reloaded.get_document_snapshot().get_ui().get_width() == 1600
        assert reloaded.get_document_snapshot().get_node_positions()["node-gate"].get_x() == 480.0
        assert reloaded.get_document_snapshot().get_node_positions()["node-aec"].get_x() == 260.0

    def test_v0_migration_and_backup_recovery_heal_primary_on_initialize(
        self,
        tmp_path: Path,
    ) -> None:
        repo = LocalJsonSettingsRepository(config_dir=tmp_path)
        repo.get_settings_path().write_text(
            json.dumps({"schema_version": 0, "app_mode": "adv", "buffer_size": 64}),
            encoding="utf-8",
        )
        store = PipelineStateStoreService(repository=repo)
        init_res = store.initialize()
        assert init_res.m_is_ok()
        outcome = init_res.m_get_data()
        assert outcome is not None and outcome.was_migrated() is True
        on_disk = json.loads(repo.get_settings_path().read_text(encoding="utf-8"))
        assert (
            on_disk[SettingsJsonKeys.SCHEMA_VERSION]
            == SettingsSchemaConstants.CURRENT_SCHEMA_VERSION
        )

        # Corrupt primary -> backup recovery heals primary so next boot loads DISK_PRIMARY
        assert store.update_global_settings({SettingsJsonKeys.BUFFER_SIZE: 256}).m_is_ok()
        repo.get_settings_path().write_text("{broken", encoding="utf-8")
        healed_store = PipelineStateStoreService(repository=repo)
        healed_init = healed_store.initialize().m_get_data()
        assert healed_init is not None
        assert healed_init.get_origin() == StorageOrigin.DISK_BACKUP
        assert repo.get_settings_path().is_file()

        next_store = PipelineStateStoreService(repository=repo)
        next_init = next_store.initialize().m_get_data()
        assert next_init is not None
        assert next_init.get_origin() == StorageOrigin.DISK_PRIMARY
        assert next_init.get_warnings() == ()

    def test_runtime_hydrator_mic_matching_stale_index_guard_and_param_reset(
        self,
        tmp_path: Path,
    ) -> None:
        discovery = DeviceDiscoveryService(backend=MockAudioBackendProvider())
        discovery.scan_devices(force_refresh=False)
        graph = DefaultPipelineCatalog.build_default_graph()
        pipeline = AudioPipelineService(graph_service=graph)
        engine = AudioEngineService(
            pipeline=pipeline,
            telemetry=TelemetryCollectorService(),
            browser_stream=BrowserAudioStreamService(),
            recorder=DualTrackRecorderService(storage_dir=tmp_path),
            stream_factory=MockAudioStreamFactory(),
            config=AudioEngineConfig(monitor_enabled=True),
        )
        hydrator = SettingsRuntimeHydrator(discovery, graph, pipeline, engine)

        # Match second mock mic ("Legacy Headset Mic", index 2) even if saved index is stale (99)
        doc = DefaultSettingsFactory.create_default_document()
        raw = doc.to_dict()
        raw_glob = raw[SettingsJsonKeys.GLOBAL]
        assert isinstance(raw_glob, dict)
        raw_glob[SettingsJsonKeys.INPUT_DEVICE_NAME] = "Legacy Headset Mic"
        raw_glob[SettingsJsonKeys.INPUT_DEVICE_INDEX] = 99
        raw_glob[SettingsJsonKeys.BUFFER_SIZE] = 256

        parsed_doc = UserSettingsDocument.from_dict(raw).m_get_data()
        assert parsed_doc is not None

        hyd_res = hydrator.hydrate_runtime(parsed_doc, preserve_monitor=False)
        assert hyd_res.m_is_ok()
        hyd_data = hyd_res.m_get_data()
        assert hyd_data is not None
        assert hyd_data[StateStoreJsonKeys.RESOLVED_INPUT_INDEX] == 2
        assert engine.get_config().get_buffer_size_preset() == BufferSizePreset.STABLE
        assert engine.get_config().is_monitor_enabled() is False

        # Unplugged named mic with stale non-None index 2 must NOT bind to Legacy Headset Mic!
        raw_unplugged = doc.to_dict()
        unp_glob = raw_unplugged[SettingsJsonKeys.GLOBAL]
        assert isinstance(unp_glob, dict)
        unp_glob[SettingsJsonKeys.INPUT_DEVICE_NAME] = "Unplugged Ghost Mic"
        unp_glob[SettingsJsonKeys.INPUT_DEVICE_INDEX] = 2
        unplugged_doc = UserSettingsDocument.from_dict(raw_unplugged).m_get_data()
        assert unplugged_doc is not None
        hyd_unplugged = hydrator.hydrate_runtime(unplugged_doc).m_get_data()
        assert hyd_unplugged is not None
        assert hyd_unplugged[StateStoreJsonKeys.RESOLVED_INPUT_INDEX] == 1
        warnings_unplugged = hyd_unplugged[StateStoreJsonKeys.WARNINGS]
        assert isinstance(warnings_unplugged, list) and len(warnings_unplugged) == 1

        # Extra stale parameter on live node must be cleared on re-hydration
        eq_node = graph.m_get_node("eq").m_get_data()
        assert eq_node is not None
        eq_node.m_set_parameter("trim", -9.0)
        assert "trim" in eq_node.m_get_all_parameters()
        assert hydrator.hydrate_runtime(doc).m_is_ok()
        assert "trim" not in eq_node.m_get_all_parameters()

        # Cyclic edges in document fall back safely to default linear chain
        cyclic_doc = UserSettingsDocument(
            schema_version=1,
            app_version="0.1.0",
            saved_at_iso=doc.get_saved_at_iso(),
            global_settings=doc.get_global_settings(),
            nodes=doc.get_nodes(),
            active_nodes=doc.get_active_nodes(),
            edges=[GraphEdge("gate", "eq"), GraphEdge("eq", "gate")],
            node_positions=doc.get_node_positions(),
            audition=AuditionSelection.s_FromNodeIds(["eq"]),
            ui=doc.get_ui(),
        )
        hyd_cyc = hydrator.hydrate_runtime(cyclic_doc).m_get_data()
        assert hyd_cyc is not None
        warnings_cyc = hyd_cyc[StateStoreJsonKeys.WARNINGS]
        assert isinstance(warnings_cyc, list) and len(warnings_cyc) >= 1
        assert graph.m_get_active_plan().m_has_complete_path() is True

    def test_offline_hydrate_arms_loopback_without_spawning_com_stream(
        self,
        tmp_path: Path,
    ) -> None:
        discovery = DeviceDiscoveryService(backend=MockAudioBackendProvider())
        discovery.scan_devices(force_refresh=False)
        graph = DefaultPipelineCatalog.build_default_graph()
        pipeline = AudioPipelineService(graph_service=graph)
        engine = AudioEngineService(
            pipeline=pipeline,
            telemetry=TelemetryCollectorService(),
            browser_stream=BrowserAudioStreamService(),
            recorder=DualTrackRecorderService(storage_dir=tmp_path),
            stream_factory=MockAudioStreamFactory(),
        )
        hydrator = SettingsRuntimeHydrator(discovery, graph, pipeline, engine)

        # Default v2 document has active + enabled AEC -> arms loopback offline without starting COM
        doc = DefaultSettingsFactory.create_default_document()
        assert engine.is_running() is False
        assert hydrator.hydrate_runtime(doc).m_is_ok()
        assert engine.is_loopback_armed() is True
        assert engine.get_loopback_service().is_enabled() is False

        # Disabling AEC disarms loopback cleanly
        raw_disabled = doc.to_dict()
        raw_nodes = raw_disabled[SettingsJsonKeys.NODES]
        assert isinstance(raw_nodes, dict)
        raw_nodes["aec"][SettingsJsonKeys.ENABLED] = False  # type: ignore[index]
        disabled_doc = UserSettingsDocument.from_dict(raw_disabled).m_get_data()
        assert disabled_doc is not None
        assert hydrator.hydrate_runtime(disabled_doc).m_is_ok()
        assert engine.is_loopback_armed() is False
        assert engine.get_loopback_service().is_enabled() is False
