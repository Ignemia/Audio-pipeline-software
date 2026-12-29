"""First-start profiles: valid chains, one change, the user's own choices kept (T-16006-01)."""

from collections.abc import Callable

import pytest

from src.config import (
    DefaultSettingsFactory,
    InMemorySettingsRepository,
    PipelineStateStoreService,
    SettingsDocumentEditor,
    UsageProfile,
    UsageProfileCatalog,
    UsageProfileService,
    UserSettingsDocument,
)
from src.dsp_core import NodeConfigMode, ServiceResult, StatusCode

PROFILES: tuple[UsageProfile, ...] = tuple(UsageProfileCatalog.s_Profiles())


class TestUsageProfiles:
    """A settings store in memory; applying is recorded instead of done."""

    def setup_method(self) -> bool:
        """Start with factory settings, as at a first start."""
        try:
            self.m_store: PipelineStateStoreService = PipelineStateStoreService(
                repository=InMemorySettingsRepository()
            )
            self.m_store.m_initialize()
            self.m_applied: list[UserSettingsDocument] = []
            self.m_service: UsageProfileService = UsageProfileService(self.m_store, self.m_record)
            return True
        except Exception:
            raise
        finally:
            pass

    def m_record(
        self, build: Callable[[], ServiceResult[UserSettingsDocument]]
    ) -> ServiceResult[dict[str, object]]:
        """Build the document and remember it."""
        try:
            built = build()
            document = built.m_get_data()
            if document is None:
                return built.m_as_error()
            self.m_applied.append(document)
            return ServiceResult.s_Ok({}, "")
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("profile", PROFILES)
    def test_every_profile_valid(self, profile: UsageProfile) -> None:
        """One straight chain; the gate before denoise; short lookahead except in the studio."""
        try:
            assert self.m_service.m_apply(profile).m_is_ok()
            assert len(self.m_applied) == 1
            document = self.m_applied[0]
            chain = document.m_get_active_nodes()
            assert chain[0] == "input" and chain[-1] == "output"
            assert chain.index("speech_gate") < chain.index("denoise")
            edges = document.m_get_edges()
            links = [(edge.m_source_id, edge.m_target_id) for edge in edges]
            assert links == list(zip(chain, chain[1:], strict=False))
            nodes = document.m_get_nodes()
            defaults = DefaultSettingsFactory.DEFAULT_NODE_PARAMS
            for node_id in chain:
                assert nodes[node_id].m_is_enabled()
                assert set(nodes[node_id].m_get_params()) == set(defaults[node_id])
            lookahead = nodes["speech_gate"].m_get_params()["lookaheadMs"]
            assert lookahead == (120 if profile == UsageProfile.STUDIO_STREAMING else 60)
            spots = document.m_get_node_positions().values()
            places = [(spot.m_get_x(), spot.m_get_y()) for spot in spots]
            assert len(set(places)) == len(places)
            assert document.m_get_global_settings().m_get_usage_profile() == profile
        except Exception:
            raise
        finally:
            pass

    def test_strengths(self) -> None:
        """Natural for the studio, Strong for meetings, Balanced for the rest."""
        try:
            limits = {
                item: (UsageProfileCatalog.s_Get(item).m_get_data() or {})["denoise"]["limit"]
                for item in PROFILES
            }
            assert limits.pop(UsageProfile.STUDIO_STREAMING) == 12.0
            assert limits.pop(UsageProfile.MEETINGS) == 42.0
            assert set(limits.values()) == {28.0}
        except Exception:
            raise
        finally:
            pass

    def test_own_choices_are_kept(self) -> None:
        """Sound devices, the model and its device do not change."""
        try:
            kept: dict[str, dict[str, object]] = {
                "denoise": {"model": "fastenhancer_m", "device": "npu"},
                "input": {"dev": "My microphone"},
                "output": {"dest": "My cable"},
                "aec": {"refDevice": "My speakers"},
                "speech_gate": {"backend": "heuristic", "failPolicy": "fail_closed"},
            }
            for node_id, params in kept.items():
                assert self.m_store.m_update_document(
                    lambda document, node_id=node_id, params=params: (
                        SettingsDocumentEditor.s_ChangeNode(document, node_id, params=params)
                    )
                ).m_is_ok()
            assert self.m_service.m_apply(UsageProfile.MEETINGS).m_is_ok()
            nodes = self.m_applied[0].m_get_nodes()
            for node_id, params in kept.items():
                after = nodes[node_id].m_get_params()
                assert {key: after[key] for key in params} == params
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("profile", PROFILES)
    def test_profile_nodes_go_to_basic_mode(self, profile: UsageProfile) -> None:
        """In Advanced the compressor ignores the whisper and yell values of a profile."""
        try:
            advanced = NodeConfigMode.ADVANCED
            written = UsageProfileCatalog.s_Get(profile).m_get_data() or {}
            others = {"input", "eq"} - set(written)
            for node_id in (*written, *others):
                assert self.m_store.m_update_document(
                    lambda document, node_id=node_id: SettingsDocumentEditor.s_ChangeNode(
                        document, node_id, mode=advanced
                    )
                ).m_is_ok()
            assert self.m_service.m_apply(profile).m_is_ok()
            nodes = self.m_applied[0].m_get_nodes()
            assert {nodes[node_id].m_get_mode() for node_id in written} == {NodeConfigMode.BASIC}
            assert all(nodes[node_id].m_get_mode() == advanced for node_id in others)
        except Exception:
            raise
        finally:
            pass

    def test_earbuds_need_no_echo_cancellation(self) -> None:
        """Only calls ask; meetings also need the node against room echo."""
        try:
            for profile, expected in (
                (UsageProfile.CALLS_AND_CARE, False),
                (UsageProfile.MEETINGS, True),
            ):
                self.m_applied.clear()
                assert self.m_service.m_apply(profile, has_earbuds=True).m_is_ok()
                assert ("aec" in self.m_applied[0].m_get_active_nodes()) == expected
        except Exception:
            raise
        finally:
            pass

    def test_skipping_only_remembers_the_answer(self) -> None:
        """ "Keep my settings" changes no node, and the question stays away."""
        try:
            before = self.m_store.m_get_state_dict()
            assert self.m_service.m_get_current() == ""
            assert self.m_service.m_apply(UsageProfile.SKIPPED).m_is_ok()
            after = self.m_store.m_get_state_dict()
            assert self.m_service.m_get_current() == "skipped" and self.m_applied == []
            assert after["nodes"] == before["nodes"] and after["graph"] == before["graph"]
        except Exception:
            raise
        finally:
            pass

    def test_refused_profile_changes_nothing(self) -> None:
        """The store is untouched when the live chain refuses the document."""
        try:
            service = UsageProfileService(
                self.m_store, lambda _: ServiceResult.s_Err("refused", StatusCode.ERROR)
            )
            before = self.m_store.m_get_state_dict()
            assert service.m_apply(UsageProfile.LIGHT_GAMING).m_is_err()
            assert service.m_apply(UsageProfile.NOT_ASKED).m_is_err()
            assert self.m_store.m_get_state_dict() == before
        except Exception:
            raise
        finally:
            pass
