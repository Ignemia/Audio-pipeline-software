"""Unimplemented filters stay locked without --test-env: catalog, API, saved and imported files."""

import json
from pathlib import Path
from typing import Any

from src.api import (
    AuditionController,
    GraphController,
    NodeController,
    SpeakerCaptureSwitch,
)
from src.api.environment_report import EnvironmentReport
from src.app import DefaultPipelineCatalog
from src.audio import WorkerCommandExecutor
from src.config import (
    DefaultDocumentSource,
    DefaultSettingsFactory,
    EnvironmentJsonKeys,
    LocalJsonSettingsRepository,
    PipelineStateStoreService,
    RuntimeEnvironmentMode,
    RuntimeEnvironmentPolicy,
    SettingsImportReport,
    TolerantSettingsLoader,
)
from src.dsp_graph import (
    AudioGraphService,
    AudioPipelineService,
    AuditionSelection,
    GraphEdge,
    InputPortRole,
)


class TestLockedStubsInNormalMode:
    """ANC Mic Input and ANC Filter cannot be used, and files naming them keep their chain."""

    @staticmethod
    def c_Build() -> tuple[RuntimeEnvironmentPolicy, AudioGraphService]:
        """Build the normal-mode policy and graph as the application does."""
        try:
            policy = RuntimeEnvironmentPolicy(mode=RuntimeEnvironmentMode.FULL_WORKSTATION)
            assert DefaultPipelineCatalog.s_RegisterCatalog(policy)
            graph = DefaultPipelineCatalog.s_BuildGraph(policy)
            return policy, graph
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_AncDocument() -> dict[str, Any]:
        """Return a settings dictionary with the ANC pair wired into the voice chain."""
        try:
            base = DefaultSettingsFactory().s_CreateDefaultDocument()
            document: dict[str, Any] = base.m_with_updates(
                active_nodes=["input", "anc_input", "anc_filter", "gate", "output"],
                edges=[
                    GraphEdge("input", "anc_filter"),
                    GraphEdge("anc_input", "anc_filter", InputPortRole.ANC_REF),
                    GraphEdge("anc_filter", "gate"),
                    GraphEdge("gate", "output"),
                ],
                audition=AuditionSelection.s_FromNodeIds(["anc_filter"]),
            ).m_to_dict()
            document["nodes"]["anc_filter"]["params"]["strength"] = 40
            return document
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Pairs(edges: list[GraphEdge]) -> set[tuple[str, str]]:
        """Return the edges as source and target id pairs."""
        try:
            return {(edge.m_get_source_id(), edge.m_get_target_id()) for edge in edges}
        except Exception:
            raise
        finally:
            pass

    def test_catalog_locks_stubs_without_test_appearance(self) -> None:
        """Verify normal mode lists the stubs as locked and keeps its own label."""
        try:
            policy, graph = self.c_Build()
            payload = EnvironmentReport.s_Describe(policy, graph)
            assert payload[EnvironmentJsonKeys.LOCKED_NODES] == ["anc_filter", "anc_input"]
            assert payload[EnvironmentJsonKeys.IMPLEMENTED_ONLY] is False
            assert payload[EnvironmentJsonKeys.LABEL] == "Full Workstation"
            assert graph.m_get_node("anc_filter").m_is_err()
        except Exception:
            raise
        finally:
            pass

    def test_api_refuses_add_wire_and_solo(self) -> None:
        """Verify node update, edge wiring and audition answer with a mode-neutral lock."""
        try:
            policy, graph = self.c_Build()
            pipeline = AudioPipelineService(graph_service=graph)
            executor = WorkerCommandExecutor()
            capture = SpeakerCaptureSwitch(None, pipeline)
            edge = {"fromNode": "node-input", "toNode": "node-anc-filter"}
            wire: dict[str, object] = {"edges": [edge]}
            answers = (
                NodeController(graph, policy, executor, capture).m_update_node(
                    {"node_id": "anc_filter"}, {"bypassed": False}
                ),
                GraphController(graph, policy, executor, capture).m_update_edges({}, wire),
                AuditionController(graph, pipeline, policy, executor, capture).m_set_audition(
                    {}, {"selected_node_ids": ["anc_input"]}
                ),
            )
            for answer in answers:
                assert answer.m_is_err()
                assert "not implemented" in answer.m_get_message()
                assert "test" not in answer.m_get_message().lower()
        except Exception:
            raise
        finally:
            pass

    def test_saved_file_keeps_chain_and_stored_values(self, tmp_path: Path) -> None:
        """Verify startup takes the stubs out of the chain and joins it again."""
        try:
            policy, graph = self.c_Build()
            defaults = DefaultDocumentSource(policy, graph)
            repo = LocalJsonSettingsRepository(config_dir=tmp_path, defaults=defaults)
            repo.m_get_settings_path().write_text(
                json.dumps(self.c_AncDocument()), encoding="utf-8"
            )
            store = PipelineStateStoreService(repository=repo, defaults=defaults)
            assert store.m_initialize().m_is_ok()
            document = store.m_get_document_snapshot()
            assert self.c_Pairs(document.m_get_edges()) == {("input", "gate"), ("gate", "output")}
            assert graph.m_replace_edges(document.m_get_edges()).m_is_ok()
            assert document.m_get_active_nodes() == ["input", "gate", "output"]
            assert document.m_get_audition().m_get_selected_ids() == ("output",)
            assert document.m_get_nodes()["anc_filter"].m_get_params()["strength"] == 40
            store.m_shutdown()
        except Exception:
            raise
        finally:
            pass

    def test_imported_file_keeps_chain(self) -> None:
        """Verify an import drops the stubs, says why, and joins the chain again."""
        try:
            policy, graph = self.c_Build()
            report = SettingsImportReport()
            loader = TolerantSettingsLoader(graph=graph, env_policy=policy)
            result = loader.m_load(
                self.c_AncDocument(), DefaultSettingsFactory().s_CreateDefaultDocument(), report
            )
            merged = result.m_get_data()
            assert result.m_is_ok() and merged is not None
            assert self.c_Pairs(merged.m_get_edges()) == {("input", "gate"), ("gate", "output")}
            assert merged.m_get_active_nodes() == ["input", "gate", "output"]
            assert merged.m_get_nodes()["anc_filter"].m_get_params()["strength"] == 40
        except Exception:
            raise
        finally:
            pass
