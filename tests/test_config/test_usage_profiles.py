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
from src.dsp_nodes.eq import EqPresetCatalog, VoicePitch

# The presets "far_quiet" and "far_noisy" of the settings page, which these setups replaced.
FAR_VALUES: dict[UsageProfile, dict[str, dict[str, object]]] = {
    UsageProfile.FAR_QUIET: {
        "input": {"trim": 5.0},
        "hpf": {"cutoff": 65, "slope": "12 dB/oct", "qFactor": 0.707},
        "gate": {"thresh": -48, "closeThresh": -54, "hold": 150, "release": 200, "floor": -40},
        "denoise": {"limit": 22, "preset": "custom"},
        "comp": {
            "thresh": -26, "ratio": 4.5, "makeup": 6.5, "knee": 6.0,
            "whisperBoost": 5.5, "yellTame": 55, "targetVol": 0.0,
        },
        "limiter": {
            "ceiling": -1.0, "reactionMode": "smooth", "release": 75, "lookahead": 3, "holdMs": 1,
        },
    },
    UsageProfile.FAR_NOISY: {
        "input": {"trim": 4.5},
        "hpf": {"cutoff": 85, "slope": "18 dB/oct", "qFactor": 0.707},
        "gate": {"thresh": -42, "closeThresh": -50, "hold": 150, "release": 200, "floor": -80},
        "denoise": {"limit": 40, "preset": "custom"},
        "comp": {
            "thresh": -24, "ratio": 4.0, "makeup": 5.5, "knee": 6.0,
            "whisperBoost": 1.5, "yellTame": 60, "targetVol": 0.0,
        },
        "limiter": {
            "ceiling": -1.5, "reactionMode": "smooth", "release": 75, "lookahead": 3, "holdMs": 1,
        },
    },
}  # fmt: skip
FAR_VOICE_PRESETS: dict[UsageProfile, str] = {
    UsageProfile.FAR_QUIET: "radio",
    UsageProfile.FAR_NOISY: "clarity",
}
LONG_LOOKAHEAD: tuple[UsageProfile, ...] = (UsageProfile.STUDIO_STREAMING, *FAR_VALUES)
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
        """One straight chain; the gate before denoise; short lookahead for talks."""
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
            assert lookahead == (120 if profile in LONG_LOOKAHEAD else 60)
            spots = document.m_get_node_positions().values()
            places = [(spot.m_get_x(), spot.m_get_y()) for spot in spots]
            assert len(set(places)) == len(places)
            assert document.m_get_global_settings().m_get_usage_profile() == profile
        except Exception:
            raise
        finally:
            pass

    def test_strengths(self) -> None:
        """Natural for the studio, Strong for meetings, Balanced for the rest beside "far"."""
        try:
            limits = {
                item: (UsageProfileCatalog.s_Get(item).m_get_data() or {})["denoise"]["limit"]
                for item in PROFILES
                if item not in FAR_VALUES
            }
            assert limits.pop(UsageProfile.STUDIO_STREAMING) == 12.0
            assert limits.pop(UsageProfile.MEETINGS) == 42.0
            assert set(limits.values()) == {28.0}
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("profile", FAR_VALUES)
    def test_a_far_microphone_gets_the_values_of_the_old_preset(
        self, profile: UsageProfile
    ) -> None:
        """The same chain, values, voice preset and microphone level, so the same sound."""
        try:
            assert self.m_service.m_apply(profile).m_is_ok()
            document = self.m_applied[0]
            assert document.m_get_active_nodes() == list(
                DefaultSettingsFactory.DEFAULT_ACTIVE_NODE_IDS
            )
            nodes = document.m_get_nodes()
            for node_id, values in FAR_VALUES[profile].items():
                params = nodes[node_id].m_get_params()
                assert {key: params[key] for key in values} == values, node_id
            preset = EqPresetCatalog.s_Find(FAR_VOICE_PRESETS[profile])
            assert preset is not None
            equalizer = nodes["eq"].m_get_params()
            assert equalizer["gains"] == list(preset.m_curves[VoicePitch.GENERAL])
            assert equalizer["frequencies"] == list(EqPresetCatalog.FREQUENCIES)
            assert nodes["eq"].m_get_active_preset() == f"{preset.m_id}:general"
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("before", "expected"),
        [("warm:low", "radio:low"), ("radio:high", "radio:high"), ("own:low", "radio:general")],
    )
    def test_a_far_microphone_keeps_the_pitch_of_the_voice(
        self, before: str, expected: str
    ) -> None:
        """The curve is the one for the voice of the preset in use, as the settings page did."""
        try:
            assert self.m_store.m_update_document(
                lambda document: SettingsDocumentEditor.s_ChangeNode(
                    document, "eq", active_preset=before
                )
            ).m_is_ok()
            assert self.m_service.m_apply(UsageProfile.FAR_QUIET).m_is_ok()
            equalizer = self.m_applied[0].m_get_nodes()["eq"]
            assert equalizer.m_get_active_preset() == expected
            preset = EqPresetCatalog.s_Find("radio")
            assert preset is not None
            curve = preset.m_curves[VoicePitch(expected.partition(":")[2])]
            assert equalizer.m_get_params()["gains"] == list(curve)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("profile", PROFILES)
    def test_only_a_far_microphone_changes_the_level(self, profile: UsageProfile) -> None:
        """The device and every other value of the microphone stay as they are."""
        try:
            own: dict[str, object] = {"dev": "My microphone", "trim": 1.5, "phaseInvert": True}
            assert self.c_Change(self.m_store, "input", own)
            before = self.m_store.m_get_document_snapshot().m_get_nodes()["input"].m_get_params()
            assert self.m_service.m_apply(profile).m_is_ok()
            level = FAR_VALUES.get(profile, {}).get("input", {})
            after = self.m_applied[0].m_get_nodes()["input"].m_get_params()
            assert after == {**before, **level}
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Change(
        store: PipelineStateStoreService, node_id: str, params: dict[str, object]
    ) -> bool:
        """Save these values of a node, as the node dialog does."""
        try:
            return store.m_update_document(
                lambda document: SettingsDocumentEditor.s_ChangeNode(
                    document, node_id, params=params
                )
            ).m_is_ok()
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("profile", UsageProfile)
    def test_a_changed_filter_leaves_the_setup(self, profile: UsageProfile) -> None:
        """Values that were saved already are no change; a missing answer stays missing."""
        try:
            assert self.m_store.m_update_document(
                lambda document: SettingsDocumentEditor.s_ChangeGlobal(
                    document, {"usage_profile": profile.value}
                )
            ).m_is_ok()
            nodes = self.m_store.m_get_document_snapshot().m_get_nodes()
            assert self.c_Change(self.m_store, "gate", nodes["gate"].m_get_params())
            assert self.m_service.m_get_current() == profile.value
            assert self.c_Change(self.m_store, "gate", {"thresh": -33.0})
            expected = "" if profile == UsageProfile.NOT_ASKED else "skipped"
            assert self.m_service.m_get_current() == expected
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
            others = {"input", "anc_filter"} - set(written)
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
