"""A rejected parameter batch leaves parameters AND live DSP state untouched (M12 finding #5).

Covers the validate-then-commit split in AudioNode.apply_parameter_batch (compressor, limiter) and
the value-only restore fallback (noise gate, which cannot pre-validate) used by the HTTP rollback.
"""

from collections.abc import Callable
from pathlib import Path

import numpy as np

from src.api.controllers import GraphController
from src.dsp_core import AudioNode, NodeConfigMode
from src.dsp_nodes.compressor import CompressorNode, CompressorParamKeys
from src.dsp_nodes.gate import GateParamKeys, NoiseGateNode
from src.dsp_nodes.limiter import LimiterParamKeys, PeakLimiterNode
from tests.test_api.test_m11_gate_api import M11GateApiHarness


class AtomicUpdateTestConstants:
    """Block geometry, signal levels, and rejected batches shared by the tests."""

    BLOCK: int = 128
    WARMUP_BLOCKS: int = 6
    TAIL_BLOCKS: int = 6
    SEED: int = 12
    NOISE_AMP: float = 0.6
    BAD_HOLD_MS: float = 99.0
    BAD_ATTACK_MS: float = 9999.0
    BAD_GATE_HOLD_MS: float = 99999.0
    GOOD_RELEASE_MS: float = 40.0
    GOOD_RATIO: float = 6.0
    GOOD_GATE_ATTACK_MS: float = 5.0
    BAD_MODE: str = "sideways"
    HTTP_BAD_REQUEST: int = 400
    HTTP_OK: int = 200
    LIMITER_ID: str = "limiter"
    LIMITER_REJECTED: dict = {
        LimiterParamKeys.RELEASE: GOOD_RELEASE_MS,
        LimiterParamKeys.HOLD_MS: BAD_HOLD_MS,
    }
    COMPRESSOR_REJECTED: dict = {
        CompressorParamKeys.RATIO: GOOD_RATIO,
        CompressorParamKeys.ATTACK: BAD_ATTACK_MS,
    }
    GATE_REJECTED: dict = {
        GateParamKeys.ATTACK: GOOD_GATE_ATTACK_MS,
        GateParamKeys.HOLD: BAD_GATE_HOLD_MS,
    }


class ResetCounter:
    """Counts reset()/m_clear_parameters() calls on a node and on named internal engines."""

    def __init__(self) -> None:
        self.calls: list[str] = []

    def wrap(self, target: object, label: str, attr: str) -> bool:
        original = getattr(target, attr)

        def counted(*args: object, **kwargs: object) -> object:
            self.calls.append(label)
            return original(*args, **kwargs)

        setattr(target, attr, counted)
        return True


class TestAtomicParameterUpdates:
    """Validate-then-commit batches and value-only rollback never disturb live DSP."""

    @classmethod
    def _blocks(cls, count: int) -> list[np.ndarray]:
        rng = np.random.default_rng(AtomicUpdateTestConstants.SEED)
        return [
            (
                rng.standard_normal(AtomicUpdateTestConstants.BLOCK)
                * AtomicUpdateTestConstants.NOISE_AMP
            ).astype(np.float32)
            for _ in range(count)
        ]

    @classmethod
    def _run_with_mid_stream_event(
        cls,
        make_node: Callable[[], AudioNode],
        event: Callable[[AudioNode], bool],
    ) -> tuple[list[np.ndarray], list[np.ndarray]]:
        """Return (reference outputs, outputs with `event(node)` applied between two blocks)."""
        total = AtomicUpdateTestConstants.WARMUP_BLOCKS + AtomicUpdateTestConstants.TAIL_BLOCKS
        blocks = cls._blocks(total)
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

    @classmethod
    def _assert_identical(cls, ref: list[np.ndarray], got: list[np.ndarray]) -> bool:
        assert len(ref) == len(got)
        for a, b in zip(ref, got, strict=True):
            assert np.array_equal(a, b)
        return True

    # ------------------------------------------------------------------ validate-then-commit

    def test_limiter_rejected_batch_changes_nothing_and_never_resets(self) -> None:
        node = PeakLimiterNode()
        counter = ResetCounter()
        counter.wrap(node, "node.reset", "m_reset")
        counter.wrap(node, "node.clear_parameters", "m_clear_parameters")
        counter.wrap(node.m_get_safety_limiter(), "limiter.reset", "m_reset")
        counter.wrap(node.m_get_safety_limiter(), "limiter.configure", "m_configure")
        counter.wrap(
            node.m_get_safety_limiter().m_get_geometry_coordinator(),
            "limiter.windows",
            "m_reconfigure_windows",
        )
        before = node.m_get_all_parameters()
        version = node.m_get_param_version()

        res = node.m_apply_parameter_batch(
            AtomicUpdateTestConstants.LIMITER_REJECTED, enabled=False, mode=NodeConfigMode.ADVANCED
        )

        assert res.m_is_err()
        single = PeakLimiterNode().m_set_parameter(
            LimiterParamKeys.HOLD_MS, AtomicUpdateTestConstants.BAD_HOLD_MS
        )
        assert res.m_get_message() == single.m_get_message()
        assert node.m_get_all_parameters() == before
        assert node.m_get_param_version() == version
        assert node.m_is_enabled() is True
        assert node.m_get_config_mode() == NodeConfigMode.BASIC
        assert counter.calls == []

    def test_limiter_rejected_batch_keeps_delay_line_continuity(self) -> None:
        def reject(node: AudioNode) -> bool:
            assert node.m_apply_parameter_batch(
                AtomicUpdateTestConstants.LIMITER_REJECTED
            ).m_is_err()
            assert GraphController._restore_node_snapshot(
                node, True, node.m_get_config_mode(), node.m_get_all_parameters()
            )
            return True

        ref, got = self._run_with_mid_stream_event(PeakLimiterNode, reject)
        assert self._assert_identical(ref, got)

    def test_limiter_invalid_reaction_mode_and_bool_are_prevalidated(self) -> None:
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

    def test_compressor_rejected_batch_changes_nothing_and_never_resets(self) -> None:
        node = CompressorNode()
        counter = ResetCounter()
        counter.wrap(node, "node.reset", "m_reset")
        counter.wrap(node, "node.clear_parameters", "m_clear_parameters")
        counter.wrap(node.m_get_ballistics(), "ballistics.reset", "m_reset")
        counter.wrap(node.m_get_detector(), "detector.reset", "m_reset")
        counter.wrap(node.m_get_delay(), "delay.reset", "m_reset")
        counter.wrap(node.m_get_ballistics(), "ballistics.configure", "m_configure")
        before = node.m_get_all_parameters()
        version = node.m_get_param_version()

        res = node.m_apply_parameter_batch(
            AtomicUpdateTestConstants.COMPRESSOR_REJECTED, mode=NodeConfigMode.ADVANCED
        )

        assert res.m_is_err()
        assert node.m_get_all_parameters() == before
        assert node.m_get_param_version() == version
        assert node.m_get_config_mode() == NodeConfigMode.BASIC
        assert counter.calls == []

    def test_compressor_rejected_batch_keeps_gain_envelope_continuity(self) -> None:
        def reject(node: AudioNode) -> bool:
            assert node.m_apply_parameter_batch(
                AtomicUpdateTestConstants.COMPRESSOR_REJECTED
            ).m_is_err()
            assert GraphController._restore_node_snapshot(
                node, True, node.m_get_config_mode(), node.m_get_all_parameters()
            )
            return True

        ref, got = self._run_with_mid_stream_event(CompressorNode, reject)
        assert self._assert_identical(ref, got)

    def test_valid_batch_still_applies_in_full(self) -> None:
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

    # ------------------------------------------------------------- value-only restore fallback

    def test_gate_rejected_batch_restores_values_without_reset(self) -> None:
        node = NoiseGateNode()
        counter = ResetCounter()
        counter.wrap(node, "node.reset", "m_reset")
        counter.wrap(node, "node.clear_parameters", "m_clear_parameters")
        counter.wrap(node.m_get_state_machine(), "state_machine.reset", "m_reset")
        counter.wrap(node.m_get_detector(), "detector.reset", "m_reset")
        counter.wrap(node.m_get_floor_tracker(), "floor_tracker.reset", "m_reset")
        counter.wrap(node.m_get_sidechain_filter(), "sidechain.reset", "m_reset")
        prev_enabled = node.m_is_enabled()
        prev_mode = node.m_get_config_mode()
        prev_params = node.m_get_all_parameters()

        res = node.m_apply_parameter_batch(AtomicUpdateTestConstants.GATE_REJECTED)
        assert res.m_is_err()
        assert GraphController._restore_node_snapshot(node, prev_enabled, prev_mode, prev_params)

        assert node.m_get_all_parameters() == prev_params
        assert node.m_is_enabled() == prev_enabled
        assert node.m_get_config_mode() == prev_mode
        assert counter.calls == []

    def test_gate_rejected_batch_keeps_state_machine_continuity(self) -> None:
        def reject(node: AudioNode) -> bool:
            prev_params = node.m_get_all_parameters()
            prev_mode = node.m_get_config_mode()
            assert node.m_apply_parameter_batch(AtomicUpdateTestConstants.GATE_REJECTED).m_is_err()
            assert GraphController._restore_node_snapshot(node, True, prev_mode, prev_params)
            return True

        ref, got = self._run_with_mid_stream_event(NoiseGateNode, reject)
        assert self._assert_identical(ref, got)

    def test_restore_snapshot_removes_stray_keys_and_restores_enabled_and_mode(self) -> None:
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

    # ------------------------------------------------------------------------- HTTP end to end

    def test_http_rejected_limiter_batch_returns_400_without_resetting_dsp(
        self, tmp_path: Path
    ) -> None:
        h = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            assert h.engine.m_start().m_is_ok()
            node = h.graph.m_get_node(AtomicUpdateTestConstants.LIMITER_ID).m_get_data()
            assert isinstance(node, PeakLimiterNode)
            counter = ResetCounter()
            counter.wrap(node, "node.reset", "m_reset")
            counter.wrap(node, "node.clear_parameters", "m_clear_parameters")
            counter.wrap(node.m_get_safety_limiter(), "limiter.reset", "m_reset")
            counter.wrap(
                node.m_get_safety_limiter().m_get_geometry_coordinator(),
                "limiter.windows",
                "m_reconfigure_windows",
            )
            path = f"/api/nodes/{AtomicUpdateTestConstants.LIMITER_ID}"
            _, before = h.request_json("GET", path)

            code, _ = h.request_json(
                "PUT", path, {"params": dict(AtomicUpdateTestConstants.LIMITER_REJECTED)}
            )
            _, after = h.request_json("GET", path)

            assert code == AtomicUpdateTestConstants.HTTP_BAD_REQUEST
            assert after["data"]["params"] == before["data"]["params"]
            assert counter.calls == []
        finally:
            h.shutdown()
