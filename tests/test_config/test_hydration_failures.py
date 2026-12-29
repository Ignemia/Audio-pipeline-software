"""Failures reported by return value while saved settings are applied."""

from unittest.mock import MagicMock

import pytest

from src.app import DefaultPipelineCatalog
from src.audio import AudioEngineConfig, DeviceDiscoveryService
from src.config import (
    DefaultSettingsFactory,
    GlobalSettingsModel,
    NodeSettingsModel,
    SettingsRuntimeHydrator,
    StateStoreConstants,
    UsageProfile,
    UsageProfileCatalog,
)
from src.config.saved_input_device_resolver import SavedInputDeviceResolver
from src.config.state_store_json_keys import StateStoreJsonKeys
from src.dsp_core import NodeIds, ServiceResult, StatusCode
from src.dsp_nodes.eq.eq_design_worker import EqDesignWorker
from src.dsp_nodes.eq.eq_param_keys import EqParamKeys
from src.dsp_nodes.eq.eq_settings import EqSettings
from src.dsp_nodes.limiter import LimiterConstants, LimiterParamKeys
from src.dsp_nodes.speech_gate import SpeechGatePresetCatalog, VadRunnerFactory
from tests.support.mock_audio_backend_provider import MockAudioBackendProvider


class TestHydrationFailures:
    """A call that answers False or an error is named, not counted as done."""

    @pytest.mark.parametrize(
        ("method", "reason"),
        [
            ("m_reset", StateStoreConstants.MSG_NODE_NOT_RESET),
            ("m_clear_parameters", StateStoreConstants.MSG_NODE_NOT_RESET),
            ("m_set_enabled", StateStoreConstants.MSG_NODE_NOT_SWITCHED),
            ("m_set_config_mode", StateStoreConstants.MSG_NODE_NOT_SWITCHED),
        ],
    )
    def test_a_node_that_answers_false_is_named(
        self, monkeypatch: pytest.MonkeyPatch, method: str, reason: str
    ) -> None:
        """A node without saved settings that cannot be prepared is listed as rejected."""
        try:
            graph = DefaultPipelineCatalog.s_BuildGraph()
            node = graph.m_get_node(NodeIds.HPF).m_get_data()
            assert node is not None
            monkeypatch.setattr(node, method, lambda *_args: False)
            hydrator = SettingsRuntimeHydrator(
                MagicMock(), graph, MagicMock(), MagicMock(), command_executor=MagicMock()
            )
            document = DefaultSettingsFactory.s_CreateDefaultDocument()
            saved = document.m_get_nodes()
            del saved[NodeIds.HPF]

            result = hydrator.m_apply_node_settings(
                saved, document.m_get_global_settings().m_get_app_mode()
            )

            assert result.m_get_data() == [f"{NodeIds.HPF}: {reason}"]
        except Exception:
            raise
        finally:
            pass

    def test_a_loaded_curve_is_the_only_one_designed(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """No flat curve is asked for while the defaults are put back before the saved values."""
        try:
            graph = DefaultPipelineCatalog.s_BuildGraph()
            hydrator = SettingsRuntimeHydrator(
                MagicMock(), graph, MagicMock(), MagicMock(), command_executor=MagicMock()
            )
            node = graph.m_get_node(NodeIds.EQ).m_get_data()
            assert node is not None
            assert node.m_set_parameter(EqParamKeys.GAINS, [-6.0] * 10).m_is_ok()
            saved = node.m_get_all_parameters()
            mode = node.m_get_config_mode()
            assert node.m_set_parameter(EqParamKeys.GAINS, [3.0] * 10).m_is_ok()
            designed: list[EqSettings] = []

            def record_design(_worker: object, settings: EqSettings, _sample_rate: int) -> bool:
                """Note what a design was asked for."""
                try:
                    designed.append(settings)
                    return True
                except Exception:
                    raise
                finally:
                    pass

            monkeypatch.setattr(EqDesignWorker, "m_submit", record_design)

            result = hydrator.m_apply_node_settings(
                {NodeIds.EQ: NodeSettingsModel(NodeIds.EQ, mode=mode, params=saved)}, mode
            )

            assert result.m_is_ok() and node.m_get_all_parameters() == saved
            assert len(designed) == 1
        except Exception:
            raise
        finally:
            pass

    def test_saved_limiter_times_survive_the_reaction_mode(self) -> None:
        """Hand-set times that equal those of "fast" are not taken for an echo in "smooth"."""
        try:
            graph = DefaultPipelineCatalog.s_BuildGraph()
            hydrator = SettingsRuntimeHydrator(
                MagicMock(), graph, MagicMock(), MagicMock(), command_executor=MagicMock()
            )
            node = graph.m_get_node(NodeIds.LIMITER).m_get_data()
            assert node is not None
            assert node.m_set_parameter(LimiterParamKeys.REACTION_MODE, "smooth").m_is_ok()
            times: dict[str, object] = {
                LimiterParamKeys.RELEASE: LimiterConstants.FAST_RELEASE_MS,
                LimiterParamKeys.LOOKAHEAD: LimiterConstants.FAST_LOOKAHEAD_MS,
                LimiterParamKeys.HOLD_MS: LimiterConstants.FAST_HOLD_MS,
            }
            assert node.m_apply_parameter_batch(times).m_is_ok()
            saved = node.m_get_all_parameters()
            mode = node.m_get_config_mode()

            result = hydrator.m_apply_node_settings(
                {NodeIds.LIMITER: NodeSettingsModel(NodeIds.LIMITER, mode=mode, params=saved)}, mode
            )

            assert result.m_is_ok()
            assert node.m_get_all_parameters() == saved
            assert node.m_create_audition_clone().m_get_all_parameters() == saved
        except Exception:
            raise
        finally:
            pass

    def test_a_detector_that_is_not_loaded_is_named(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The answer of the hydration says so, beside its other warnings."""
        try:
            graph = DefaultPipelineCatalog.s_BuildGraph()
            broken: ServiceResult[object] = ServiceResult.s_Err("the model file is broken")
            monkeypatch.setattr(VadRunnerFactory, "m_create", lambda *_: broken)
            pipeline, engine, executor = MagicMock(), MagicMock(), MagicMock()
            engine.m_get_config.return_value = AudioEngineConfig()
            pipeline.m_switch_audition.return_value = ServiceResult.s_Ok(True)
            executor.m_execute.return_value = ServiceResult.s_Ok([])
            document = DefaultSettingsFactory.s_CreateDefaultDocument()
            nodes = document.m_get_nodes()
            hydrator = SettingsRuntimeHydrator(
                DeviceDiscoveryService(backend=MockAudioBackendProvider()),
                graph,
                pipeline,
                engine,
                command_executor=executor,
            )

            gate = nodes[NodeIds.SPEECH_GATE].m_with_updates(params={"backend": "heuristic"})
            changed = document.m_with_updates(nodes={**nodes, NodeIds.SPEECH_GATE: gate})

            result = hydrator.m_hydrate_runtime(changed)

            hydration = result.m_get_data()
            assert hydration is not None, result.m_get_message()
            warnings = hydration[StateStoreJsonKeys.WARNINGS]
            assert isinstance(warnings, list)
            assert StateStoreConstants.MSG_DETECTOR_NOT_PREPARED in warnings
        except Exception:
            raise
        finally:
            pass

    def test_a_failed_device_scan_is_not_a_missing_microphone(self) -> None:
        """The warning says that the devices could not be listed."""
        try:
            backend = MockAudioBackendProvider()
            backend.m_host_apis = []

            hydrator = SettingsRuntimeHydrator(
                DeviceDiscoveryService(backend=backend), MagicMock(), MagicMock(), MagicMock()
            )
            found = hydrator.m_find_microphone(GlobalSettingsModel())

            assert found.m_index is None and found.m_failed
            warning = found.m_warning
            assert warning is not None
            assert warning.startswith(StateStoreConstants.MSG_DEVICE_SCAN_FAILED)
        except Exception:
            raise
        finally:
            pass

    def test_a_crashed_lookup_is_not_silent(self) -> None:
        """The warning says that the microphone could not be looked up."""
        try:
            discovery = MagicMock()
            discovery.m_get_default_input.side_effect = RuntimeError("driver gone")

            found = SavedInputDeviceResolver(discovery).m_resolve(GlobalSettingsModel())

            assert found.m_index is None and found.m_failed
            warning = found.m_warning
            assert warning is not None
            assert warning.startswith(StateStoreConstants.MSG_DEVICE_LOOKUP_FAILED)
        except Exception:
            raise
        finally:
            pass

    def test_a_missing_speech_gate_preset_gives_no_profile(
        self, monkeypatch: pytest.MonkeyPatch, logged_failures: list[str]
    ) -> None:
        """A profile is not offered for use with the defaults in place of its preset."""
        try:
            monkeypatch.setattr(SpeechGatePresetCatalog, "s_GetPreset", lambda _name: None)

            result = UsageProfileCatalog.s_Get(UsageProfile.LIGHT_GAMING)

            assert result.m_get_code() == StatusCode.ERROR
            assert "preset missing" not in result.m_get_message()
            assert any("Speech gate preset missing" in entry for entry in logged_failures)
        except Exception:
            raise
        finally:
            pass
