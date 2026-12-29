"""Audition clone by construction (refactor stage S4.4-C)."""

import numpy as np
import pytest

from src.app import DefaultPipelineCatalog
from src.dsp_core import AudioNode, NodeConfigMode, ServiceResult
from tests.support.batch_contract_constants import BatchContractConstants

RATE = 48000
OTHER_RATE = 44100


class TestCloneByConstruction:
    """Every node clones with equal configuration and independent DSP state."""

    @staticmethod
    def c_Node(node_id: str, rate: int = RATE) -> AudioNode:
        """A catalog node with its default settings."""
        try:
            node = DefaultPipelineCatalog.s_BuildRegistry().m_create(node_id, rate).m_get_data()
            assert node is not None
            return node
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Changed(node_id: str) -> AudioNode:
        """A catalog node in advanced mode in which one setting differs from its default."""
        try:
            key, value = BatchContractConstants.CASES[node_id][:2]
            node = TestCloneByConstruction.c_Node(node_id)
            assert node.m_set_config_mode(NodeConfigMode.ADVANCED)
            assert node.m_get_all_parameters()[key] != value, "not a change"
            assert node.m_set_parameter(key, value).m_is_ok()
            assert node.m_get_all_parameters()[key] == value
            return node
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Sound(node: AudioNode) -> np.ndarray:
        """What the node makes of the same half second of quiet and loud noise."""
        try:
            block = BatchContractConstants.BLOCK
            noise = np.random.default_rng(BatchContractConstants.SEED).uniform(-0.8, 0.8, RATE // 2)
            noise[: RATE // 4] *= 0.05
            sound = noise.astype(np.float32)
            starts = range(0, sound.shape[0] - block + 1, block)
            return np.concatenate([node.m_process(sound[at : at + block]).copy() for at in starts])
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("node_id", list(BatchContractConstants.CASES))
    def test_a_changed_setting_reaches_the_clone(self, node_id: str) -> None:
        """The clone has the setting, shows it and sounds exactly like its source."""
        try:
            node = self.c_Changed(node_id)
            clone = node.m_create_audition_clone()
            assert clone.m_get_all_parameters() == node.m_get_all_parameters()
            np.testing.assert_array_equal(self.c_Sound(clone), self.c_Sound(node))
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("rate", [RATE, OTHER_RATE])
    @pytest.mark.parametrize("node_id", list(BatchContractConstants.CASES))
    def test_sync_gives_every_setting_and_the_rate(self, node_id: str, rate: int) -> None:
        """A default node, also one at another rate, becomes the same as its source."""
        try:
            node = self.c_Changed(node_id)
            target = self.c_Node(node_id, rate)
            assert target.m_get_all_parameters() != node.m_get_all_parameters()
            assert target.m_sync_from(node) is True
            assert target.m_get_sample_rate() == RATE
            assert target.m_get_config_mode() == NodeConfigMode.ADVANCED
            assert target.m_get_all_parameters() == node.m_get_all_parameters()
            assert target.m_get_param_version() == node.m_get_param_version()
            np.testing.assert_array_equal(self.c_Sound(target), self.c_Sound(node))
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("refusal", ["m_apply_parameter_batch", "m_set_sample_rate"])
    def test_a_refused_copy_is_reported(
        self, monkeypatch: pytest.MonkeyPatch, refusal: str
    ) -> None:
        """The version stays behind, so the next pass tries again."""
        try:
            node = self.c_Changed("comp")
            target = self.c_Node("comp", OTHER_RATE)
            version = target.m_get_param_version()
            monkeypatch.setattr(target, refusal, lambda *_args, **_named: ServiceResult.s_Err("no"))
            assert target.m_sync_from(node) is False
            assert target.m_get_param_version() == version
        except Exception:
            raise
        finally:
            pass

    def test_clone_preserves_configuration_for_every_node(self) -> None:
        """Verify cloned nodes copy config, enabled, mode, and parameters identically."""
        try:
            registry = DefaultPipelineCatalog.s_BuildRegistry()
            for meta in registry.m_list_meta():
                node = self.c_Node(meta.m_node_id)
                node.m_set_enabled(False)
                node.m_set_config_mode(NodeConfigMode.ADVANCED)
                clone = node.m_create_audition_clone()
                assert type(clone) is type(node)
                assert (
                    clone.m_get_node_id() == node.m_get_node_id()
                    and clone.m_get_name() == node.m_get_name()
                )
                assert (
                    clone.m_get_implementation_status() == node.m_get_implementation_status()
                )
                assert clone.m_is_enabled() is False
                assert clone.m_get_config_mode() == NodeConfigMode.ADVANCED
                assert clone.m_get_sample_rate() == node.m_get_sample_rate()
                assert clone.m_get_all_parameters() == node.m_get_all_parameters()
        except Exception:
            raise
        finally:
            pass

    def test_clone_state_is_independent(self) -> None:
        """Verify processing or updating a clone leaves original node state untouched."""
        try:
            block = 128
            trim_val = 6.0
            node = self.c_Node("input")
            node.m_set_parameter("trim", trim_val)
            clone = node.m_create_audition_clone()
            assert clone.m_get_all_parameters()["trim"] == trim_val
            tone = np.full(block, 0.3, dtype=np.float32)
            clone.m_process(tone.copy())
            assert clone.m_get_telemetry().m_to_dict()["custom_metrics"]["dc_offset_est"] != 0.0
            assert (
                node.m_get_telemetry().m_to_dict()["custom_metrics"].get("dc_offset_est", 0.0)
                == 0.0
            )
            clone.m_set_parameter("trim", 0.0)
            assert node.m_get_all_parameters()["trim"] == trim_val
        except Exception:
            raise
        finally:
            pass
