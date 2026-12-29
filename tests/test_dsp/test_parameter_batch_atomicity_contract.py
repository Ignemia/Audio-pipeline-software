"""Standing contract: every implemented node rejects an invalid batch atomically (plan 12-003).

A batch whose last key is invalid must leave every parameter, the parameter version and the
live DSP state untouched, without any snapshot restore by the caller. Gate and AEC used to rely
on the HTTP value-only restore (KD-004 residual 1); this contract makes pre-validation mandatory.
"""

from collections.abc import Callable

import numpy as np
import pytest

from src.dsp_core import (
    AudioNode,
    DspBaseConstants,
    NodeConfigMode,
    NodeImplementationStatus,
    NodeRegistry,
    ServiceResult,
)
from src.dsp_nodes.aec import AecParamKeys, EchoCancellationNode
from src.dsp_nodes.default_node_catalog import DefaultNodeCatalog
from src.dsp_nodes.gate import GateParamKeys, NoiseGateNode
from src.dsp_nodes.limiter import LimiterParamKeys, LimiterReactionMode, PeakLimiterNode
from tests.support.batch_contract_constants import BatchContractConstants
from tests.support.reset_counter import ResetCounter


class TestParameterBatchAtomicityContract:
    """Validate-then-commit holds for every implemented catalog node."""

    @staticmethod
    def c_ImplementedIds() -> list[str]:
        """Return the node id of every implemented catalog entry."""
        try:
            return [
                entry.m_meta.m_node_id
                for entry in DefaultNodeCatalog.s_Entries()
                if entry.m_meta.m_implementation_status == NodeImplementationStatus.IMPLEMENTED
            ]
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_CreateNode(node_id: str) -> AudioNode:
        """Create ``node_id`` through a NodeRegistry populated from the default catalog."""
        try:
            registry = NodeRegistry()
            assert DefaultNodeCatalog.s_RegisterAll(registry).m_is_ok()
            res = registry.m_create(node_id, DspBaseConstants.DEFAULT_SAMPLE_RATE)
            node = res.m_get_data()
            assert res.m_is_ok() and node is not None, res.m_get_message()
            return node
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_ApplyChangingAll(node: AudioNode, batch: dict[str, object]) -> bool:
        """Apply ``batch`` together with another enabled state and mode; True if rejected."""
        try:
            mode = next(mode for mode in NodeConfigMode if mode != node.m_get_config_mode())
            result = node.m_apply_parameter_batch(batch, enabled=not node.m_is_enabled(), mode=mode)
            return result.m_is_err()
        except Exception:
            raise
        finally:
            pass

    @classmethod
    def c_AssertRejectedUntouched(cls, node: AudioNode, batch: dict[str, object]) -> bool:
        """Apply ``batch``, expect rejection, and verify nothing changed or reset."""
        try:
            counter = ResetCounter()
            counter.m_wrap(node, "node.reset", "m_reset")
            counter.m_wrap(node, "node.clear_parameters", "m_clear_parameters")
            prev_params = node.m_get_all_parameters()
            prev_version = node.m_get_param_version()
            prev_enabled = node.m_is_enabled()
            prev_mode = node.m_get_config_mode()
            rejected = cls.c_ApplyChangingAll(node, batch)
            assert rejected, f"{node.m_get_node_id()} accepted invalid batch {batch}"
            assert node.m_get_all_parameters() == prev_params
            assert node.m_get_param_version() == prev_version
            assert node.m_is_enabled() == prev_enabled
            assert node.m_get_config_mode() == prev_mode
            assert counter.m_calls == []
            return True
        except Exception:
            raise
        finally:
            pass

    @classmethod
    def c_RunWithMidStreamReject(
        cls, make_node: Callable[[], AudioNode], batch: dict[str, object]
    ) -> tuple[list[np.ndarray], list[np.ndarray]]:
        """Return (reference, test) outputs where the test node gets ``batch`` mid-stream."""
        try:
            total = BatchContractConstants.WARMUP_BLOCKS + BatchContractConstants.TAIL_BLOCKS
            rng = np.random.default_rng(BatchContractConstants.SEED)
            blocks = [
                (
                    rng.standard_normal(BatchContractConstants.BLOCK)
                    * BatchContractConstants.NOISE_AMP
                ).astype(np.float32)
                for _ in range(total)
            ]
            ref_node = make_node()
            test_node = make_node()
            ref_out: list[np.ndarray] = []
            test_out: list[np.ndarray] = []
            for idx, block in enumerate(blocks):
                if idx == BatchContractConstants.WARMUP_BLOCKS:
                    assert cls.c_ApplyChangingAll(test_node, batch)
                ref_out.append(ref_node.m_process(block.copy()).copy())
                test_out.append(test_node.m_process(block.copy()).copy())
            return ref_out, test_out
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_RefuseKey(node: AudioNode, refused_key: str, monkeypatch: pytest.MonkeyPatch) -> bool:
        """Let the setter of ``node`` refuse ``refused_key`` and take every other key."""
        try:
            take = node.m_set_parameter

            def set_parameter(name: str, value: object) -> ServiceResult[bool]:
                """Refuse the one key."""
                try:
                    if name == refused_key:
                        return ServiceResult.s_Err("refused", data=False)
                    return take(name, value)
                except Exception:
                    raise
                finally:
                    pass

            monkeypatch.setattr(node, "m_set_parameter", set_parameter)
            return True
        except Exception:
            raise
        finally:
            pass

    @classmethod
    def c_Batch(cls, node_id: str) -> dict[str, object]:
        """Return the rejected batch (valid key first, invalid key last) for ``node_id``."""
        try:
            good_key, good_val, bad_key, bad_val = BatchContractConstants.CASES[node_id]
            return {good_key: good_val, bad_key: bad_val}
        except Exception:
            raise
        finally:
            pass

    def test_gate_rejected_batch_applies_nothing(self) -> None:
        """T-M12-003-01: gate rejects a bad batch with no restore and no DSP disturbance."""
        try:
            batch = self.c_Batch(NoiseGateNode().m_get_node_id())
            assert self.c_AssertRejectedUntouched(NoiseGateNode(), batch)
            ref, got = self.c_RunWithMidStreamReject(NoiseGateNode, batch)
            for a, b in zip(ref, got, strict=True):
                assert np.array_equal(a, b)
        except Exception:
            raise
        finally:
            pass

    def test_aec_rejected_batch_applies_nothing(self) -> None:
        """T-M12-003-02: AEC rejects a bad batch, including a valid tailMs before the bad key."""
        try:
            batch = self.c_Batch(EchoCancellationNode().m_get_node_id())
            tail_batch: dict[str, object] = {
                AecParamKeys.TAIL_MS: 64.0,
                AecParamKeys.DELAY_MODE: "sideways",
            }
            assert self.c_AssertRejectedUntouched(EchoCancellationNode(), batch)
            assert self.c_AssertRejectedUntouched(EchoCancellationNode(), tail_batch)
            ref, got = self.c_RunWithMidStreamReject(EchoCancellationNode, tail_batch)
            for a, b in zip(ref, got, strict=True):
                assert np.array_equal(a, b)
        except Exception:
            raise
        finally:
            pass

    def test_gate_rejects_bad_detect_mode_before_commit(self) -> None:
        """A bad enum value at the end of a gate batch is caught by pre-validation."""
        try:
            key, bad = BatchContractConstants.BAD_TYPED_CASES[NoiseGateNode().m_get_node_id()]
            batch: dict[str, object] = {GateParamKeys.ATTACK: 5.0, key: bad}
            assert self.c_AssertRejectedUntouched(NoiseGateNode(), batch)
        except Exception:
            raise
        finally:
            pass

    def test_contract_table_covers_every_implemented_node(self) -> None:
        """Standing gate: a new implemented node must add a row to BatchContractConstants."""
        try:
            ids = set(self.c_ImplementedIds())
            missing = ids - set(BatchContractConstants.CASES)
            assert not missing, f"Add batch contract rows for: {sorted(missing)}"
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("node_id", c_ImplementedIds())
    def test_all_registered_nodes_follow_the_contract(self, node_id: str) -> None:
        """T-M12-003-05: every implemented node rejects an invalid batch atomically."""
        try:
            assert node_id in BatchContractConstants.CASES
            good_key, good_val, _bad_key, _bad_val = BatchContractConstants.CASES[node_id]
            node = self.c_CreateNode(node_id)
            assert node.m_get_all_parameters().get(good_key) != good_val
            assert self.c_AssertRejectedUntouched(node, self.c_Batch(node_id))
            ref, got = self.c_RunWithMidStreamReject(
                lambda: self.c_CreateNode(node_id), self.c_Batch(node_id)
            )
            for expected, actual in zip(ref, got, strict=True):
                np.testing.assert_array_equal(actual, expected)
            version = node.m_get_param_version()
            assert node.m_apply_parameter_batch({good_key: good_val}).m_is_ok()
            assert node.m_get_param_version() > version
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("node_id", c_ImplementedIds())
    def test_a_refusal_in_the_middle_takes_back_the_whole_batch(
        self, node_id: str, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A setter that refuses a value the check let through leaves the old settings."""
        try:
            good_key, good_val, _bad_key, _bad_val = BatchContractConstants.CASES[node_id]
            node = self.c_CreateNode(node_id)
            old = (node.m_get_all_parameters(), node.m_is_enabled(), node.m_get_config_mode())
            self.c_RefuseKey(node, "refused", monkeypatch)
            assert self.c_ApplyChangingAll(node, {good_key: good_val, "refused": 1})
            now = (node.m_get_all_parameters(), node.m_is_enabled(), node.m_get_config_mode())
            assert now == old
        except Exception:
            raise
        finally:
            pass

    def test_a_refusal_takes_back_the_reaction_mode_of_the_limiter(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """What a node switches before the single values is taken back as well."""
        try:
            node = PeakLimiterNode()
            old = node.m_get_all_parameters()
            self.c_RefuseKey(node, "refused", monkeypatch)
            other = next(
                mode.value
                for mode in LimiterReactionMode
                if mode.value != old[LimiterParamKeys.REACTION_MODE]
            )
            batch: dict[str, object] = {LimiterParamKeys.REACTION_MODE: other, "refused": 1}
            assert node.m_apply_parameter_batch(batch).m_is_err()
            assert node.m_get_all_parameters() == old
        except Exception:
            raise
        finally:
            pass
