"""A rejected parameter batch leaves parameters AND live DSP state untouched (M12 finding #5).

Covers the validate-then-commit split in AudioNode.m_apply_parameter_batch (compressor, limiter)
and the value-only restore used by HTTP rollback (the noise gate pre-validates since Task 12-003;
the whole-catalog contract lives in test_parameter_batch_atomicity_contract.py).
"""

from collections.abc import Callable
from http import HTTPStatus
from pathlib import Path

import numpy as np
import pytest

from src.dsp_core import AudioNode, NodeConfigMode
from src.dsp_nodes.compressor import CompressorNode, CompressorParamKeys
from src.dsp_nodes.gate import (
    AmbientNoiseFloorTracker,
    GateLevelDetector,
    GateSidechainFilter,
    NoiseGateNode,
    NoiseGateStateMachine,
)
from src.dsp_nodes.limiter import LimiterParamKeys, PeakLimiterNode
from tests.support.api_harness import ApiHarness
from tests.support.atomic_update_test_constants import AtomicUpdateTestConstants
from tests.support.reset_counter import ResetCounter


class TestAtomicParameterUpdates:
    """Validate-then-commit batches and value-only rollback never disturb live DSP."""

    @classmethod
    def c_WrapParts(
        cls,
        monkeypatch: pytest.MonkeyPatch,
        counter: ResetCounter,
        parts: tuple[tuple[type, str, str], ...],
    ) -> bool:
        """Count calls on the classes of a node's parts until the test ends."""
        try:
            for part, label, method in parts:
                monkeypatch.setattr(part, method, getattr(part, method))
                counter.m_wrap(part, label, method)
            return True
        except Exception:
            raise
        finally:
            pass

    @classmethod
    def c_Blocks(cls, count: int) -> list[np.ndarray]:
        """Return deterministic pseudo-random audio blocks."""
        try:
            rng = np.random.default_rng(AtomicUpdateTestConstants.SEED)
            return [
                (
                    rng.standard_normal(AtomicUpdateTestConstants.BLOCK)
                    * AtomicUpdateTestConstants.NOISE_AMP
                ).astype(np.float32)
                for _ in range(count)
            ]
        except Exception:
            raise
        finally:
            pass

    @classmethod
    def c_RunWithMidStreamEvent(
        cls,
        make_node: Callable[[], AudioNode],
        event: Callable[[AudioNode], bool],
    ) -> tuple[list[np.ndarray], list[np.ndarray]]:
        """Return (reference outputs, outputs with ``event(node)`` applied between two blocks)."""
        try:
            total = AtomicUpdateTestConstants.WARMUP_BLOCKS + AtomicUpdateTestConstants.TAIL_BLOCKS
            blocks = cls.c_Blocks(total)
            ref_node = make_node()
            test_node = make_node()
            ref_out: list[np.ndarray] = []
            test_out: list[np.ndarray] = []
            for idx, block in enumerate(blocks):
                if idx == AtomicUpdateTestConstants.WARMUP_BLOCKS:
                    event(test_node)
                ref_out.append(ref_node.m_process(block.copy()).copy())
                test_out.append(test_node.m_process(block.copy()).copy())
            return ref_out, test_out
        except Exception:
            raise
        finally:
            pass

    @classmethod
    def c_AssertIdentical(cls, ref: list[np.ndarray], got: list[np.ndarray]) -> bool:
        """Verify elementwise equality across block sequences."""
        try:
            assert len(ref) == len(got)
            for a, b in zip(ref, got, strict=True):
                assert np.array_equal(a, b)
            return True
        except Exception:
            raise
        finally:
            pass

    def test_limiter_rejected_batch_changes_nothing_and_never_resets(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Verify rejected PeakLimiter batch mutates zero state and triggers zero resets."""
        try:
            node = PeakLimiterNode()
            counter = ResetCounter()
            counter.m_wrap(node, "node.reset", "m_reset")
            counter.m_wrap(node, "node.clear_parameters", "m_clear_parameters")
            single = PeakLimiterNode().m_set_parameter(
                LimiterParamKeys.HOLD_MS, AtomicUpdateTestConstants.BAD_HOLD_MS
            )
            self.c_WrapParts(monkeypatch, counter, AtomicUpdateTestConstants.LIMITER_PARTS)
            before = node.m_get_all_parameters()
            version = node.m_get_param_version()

            res = node.m_apply_parameter_batch(
                AtomicUpdateTestConstants.LIMITER_REJECTED,
                enabled=False,
                mode=NodeConfigMode.ADVANCED,
            )

            assert res.m_is_err()
            assert res.m_get_message() == single.m_get_message()
            assert node.m_get_all_parameters() == before
            assert node.m_get_param_version() == version
            assert node.m_is_enabled() is True
            assert node.m_get_config_mode() == NodeConfigMode.BASIC
            assert counter.m_calls == []
        except Exception:
            raise
        finally:
            pass

    def test_limiter_rejected_batch_keeps_delay_line_continuity(self) -> None:
        """Verify failed PeakLimiter batch preserves delay-line continuity across blocks."""
        try:

            def reject(node: AudioNode) -> bool:
                """Apply rejected batch and restore snapshot."""
                try:
                    assert node.m_apply_parameter_batch(
                        AtomicUpdateTestConstants.LIMITER_REJECTED
                    ).m_is_err()
                    assert node.m_restore_parameter_snapshot(
                        node.m_get_all_parameters(), True, node.m_get_config_mode()
                    ).m_is_ok()
                    return True
                except Exception:
                    raise
                finally:
                    pass

            ref, got = self.c_RunWithMidStreamEvent(PeakLimiterNode, reject)
            assert self.c_AssertIdentical(ref, got)
        except Exception:
            raise
        finally:
            pass

    def test_limiter_invalid_reaction_mode_and_bool_are_prevalidated(self) -> None:
        """Verify invalid reactionMode and boolean truePeak values fail pre-validation."""
        try:
            node = PeakLimiterNode()
            before = node.m_get_all_parameters()
            bad_batches: list[dict[str, object]] = [
                {
                    LimiterParamKeys.RELEASE: AtomicUpdateTestConstants.GOOD_RELEASE_MS,
                    LimiterParamKeys.REACTION_MODE: AtomicUpdateTestConstants.BAD_MODE,
                },
                {
                    LimiterParamKeys.RELEASE: AtomicUpdateTestConstants.GOOD_RELEASE_MS,
                    LimiterParamKeys.TRUE_PEAK: AtomicUpdateTestConstants.BAD_MODE,
                },
            ]
            for bad in bad_batches:
                assert node.m_apply_parameter_batch(bad).m_is_err()
                assert node.m_get_all_parameters() == before
        except Exception:
            raise
        finally:
            pass

    def test_compressor_rejected_batch_changes_nothing_and_never_resets(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Verify rejected Compressor batch mutates zero state and triggers zero resets."""
        try:
            node = CompressorNode()
            counter = ResetCounter()
            counter.m_wrap(node, "node.reset", "m_reset")
            counter.m_wrap(node, "node.clear_parameters", "m_clear_parameters")
            self.c_WrapParts(monkeypatch, counter, AtomicUpdateTestConstants.COMPRESSOR_PARTS)
            before = node.m_get_all_parameters()
            version = node.m_get_param_version()

            res = node.m_apply_parameter_batch(
                AtomicUpdateTestConstants.COMPRESSOR_REJECTED, mode=NodeConfigMode.ADVANCED
            )

            assert res.m_is_err()
            assert node.m_get_all_parameters() == before
            assert node.m_get_param_version() == version
            assert node.m_get_config_mode() == NodeConfigMode.BASIC
            assert counter.m_calls == []
        except Exception:
            raise
        finally:
            pass

    def test_compressor_rejected_batch_keeps_gain_envelope_continuity(self) -> None:
        """Verify failed Compressor batch preserves ballistics envelope continuity."""
        try:

            def reject(node: AudioNode) -> bool:
                """Apply rejected compressor batch and restore snapshot."""
                try:
                    assert node.m_apply_parameter_batch(
                        AtomicUpdateTestConstants.COMPRESSOR_REJECTED
                    ).m_is_err()
                    assert node.m_restore_parameter_snapshot(
                        node.m_get_all_parameters(), True, node.m_get_config_mode()
                    ).m_is_ok()
                    return True
                except Exception:
                    raise
                finally:
                    pass

            ref, got = self.c_RunWithMidStreamEvent(CompressorNode, reject)
            assert self.c_AssertIdentical(ref, got)
        except Exception:
            raise
        finally:
            pass

    def test_valid_batch_still_applies_in_full(self) -> None:
        """Verify valid Compressor parameter batches still apply atomically."""
        try:
            node = CompressorNode()
            res = node.m_apply_parameter_batch(
                {
                    CompressorParamKeys.RATIO: AtomicUpdateTestConstants.GOOD_RATIO,
                    CompressorParamKeys.RELEASE: AtomicUpdateTestConstants.GOOD_RELEASE_MS,
                }
            )
            assert res.m_is_ok()
            params = node.m_get_all_parameters()
            assert params[CompressorParamKeys.RATIO] == AtomicUpdateTestConstants.GOOD_RATIO
            assert params[CompressorParamKeys.RELEASE] == AtomicUpdateTestConstants.GOOD_RELEASE_MS
        except Exception:
            raise
        finally:
            pass

    def test_gate_rejected_batch_restores_values_without_reset(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Verify NoiseGate rollback restores previous parameter values without reset."""
        try:
            node = NoiseGateNode()
            counter = ResetCounter()
            counter.m_wrap(node, "node.reset", "m_reset")
            counter.m_wrap(node, "node.clear_parameters", "m_clear_parameters")
            for engine_class in (
                NoiseGateStateMachine,
                GateLevelDetector,
                AmbientNoiseFloorTracker,
                GateSidechainFilter,
            ):
                monkeypatch.setattr(engine_class, "m_reset", engine_class.m_reset)
                counter.m_wrap(engine_class, f"{engine_class.__name__}.reset", "m_reset")
            prev_enabled = node.m_is_enabled()
            prev_mode = node.m_get_config_mode()
            prev_params = node.m_get_all_parameters()

            res = node.m_apply_parameter_batch(AtomicUpdateTestConstants.GATE_REJECTED)
            assert res.m_is_err()
            restored = node.m_restore_parameter_snapshot(prev_params, prev_enabled, prev_mode)
            assert restored.m_is_ok()

            assert node.m_get_all_parameters() == prev_params
            assert node.m_is_enabled() == prev_enabled
            assert node.m_get_config_mode() == prev_mode
            assert counter.m_calls == []
        except Exception:
            raise
        finally:
            pass

    def test_gate_rejected_batch_keeps_state_machine_continuity(self) -> None:
        """Verify NoiseGate rollback preserves live state-machine envelope."""
        try:

            def reject(node: AudioNode) -> bool:
                """Apply rejected gate batch and restore prior parameter snapshot."""
                try:
                    prev_params = node.m_get_all_parameters()
                    prev_mode = node.m_get_config_mode()
                    assert node.m_apply_parameter_batch(
                        AtomicUpdateTestConstants.GATE_REJECTED
                    ).m_is_err()
                    restored = node.m_restore_parameter_snapshot(prev_params, True, prev_mode)
                    assert restored.m_is_ok()
                    return True
                except Exception:
                    raise
                finally:
                    pass

            ref, got = self.c_RunWithMidStreamEvent(NoiseGateNode, reject)
            assert self.c_AssertIdentical(ref, got)
        except Exception:
            raise
        finally:
            pass

    def test_restore_snapshot_removes_stray_keys_and_restores_enabled_and_mode(self) -> None:
        """Verify snapshot restore prunes stray parameter keys and restores flags."""
        try:
            node = PeakLimiterNode()
            prev_params = node.m_get_all_parameters()
            node.m_set_enabled(False)
            node.m_set_config_mode(NodeConfigMode.ADVANCED)
            node.m_set_parameter(LimiterParamKeys.CEILING, -3.0)
            node.m_set_parameter("strayKey", 1)

            res = node.m_restore_parameter_snapshot(prev_params, True, NodeConfigMode.BASIC)

            assert res.m_is_ok()
            assert node.m_get_all_parameters() == prev_params
            assert node.m_is_enabled() is True
            assert node.m_get_config_mode() == NodeConfigMode.BASIC
        except Exception:
            raise
        finally:
            pass

    def test_http_rejected_limiter_batch_returns_400_without_resetting_dsp(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Verify HTTP PUT invalid batch returns 400 and leaves live node unreset."""
        h = ApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            assert h.m_engine.m_start().m_is_ok()
            node = h.m_graph.m_get_node(AtomicUpdateTestConstants.LIMITER_ID).m_get_data()
            assert isinstance(node, PeakLimiterNode)
            counter = ResetCounter()
            counter.m_wrap(node, "node.reset", "m_reset")
            counter.m_wrap(node, "node.clear_parameters", "m_clear_parameters")
            self.c_WrapParts(monkeypatch, counter, AtomicUpdateTestConstants.LIMITER_PARTS)
            path = f"/api/nodes/{AtomicUpdateTestConstants.LIMITER_ID}"
            _, before = h.m_request_json("GET", path)

            code, _ = h.m_request_json(
                "PUT", path, {"params": dict(AtomicUpdateTestConstants.LIMITER_REJECTED)}
            )
            _, after = h.m_request_json("GET", path)

            assert code == HTTPStatus.BAD_REQUEST
            assert after["data"]["params"] == before["data"]["params"]
            assert counter.m_calls == []
        except Exception:
            raise
        finally:
            h.m_shutdown()
