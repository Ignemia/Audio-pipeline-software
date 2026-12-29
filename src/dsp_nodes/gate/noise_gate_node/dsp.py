"""DSP engine coordination and block-processing helpers for NoiseGateNode."""

import numpy as np

from src.dsp_core import NodeTelemetry
from src.dsp_math import CircularDelayLine, SampleSanitizer
from src.dsp_nodes.gate.ambient_noise_floor_tracker import AmbientNoiseFloorTracker
from src.dsp_nodes.gate.enums import GateDetectMode
from src.dsp_nodes.gate.gate_level_detector import GateLevelDetector
from src.dsp_nodes.gate.gate_parameter_config import GateParameterConfig
from src.dsp_nodes.gate.gate_sidechain_filter import GateSidechainFilter
from src.dsp_nodes.gate.noise_gate_node.utils import Gate_Publish_Telemetry
from src.dsp_nodes.gate.noise_gate_state_machine import NoiseGateStateMachine
from src.dsp_nodes.gate.room_noise_calibrator import RoomNoiseCalibrator


def Gate_Reconfigure_Engines(
    sample_rate: int,
    sidechain_filter: GateSidechainFilter,
    floor_tracker: AmbientNoiseFloorTracker,
    detector: GateLevelDetector,
    state_machine: NoiseGateStateMachine,
    sidechain_enabled: bool,
    sidechain_hpf_hz: float,
    sidechain_lpf_hz: float,
    detect_mode: GateDetectMode,
    rms_window_ms: float,
    attack_ms: float,
    hold_ms: float,
    release_ms: float,
    floor_db: float,
) -> bool:
    """Reconfigure all Noise Gate sub-engines; False if one of them refused."""
    try:
        configured = (
            sidechain_filter.m_configure(
                sample_rate=sample_rate,
                enabled=sidechain_enabled,
                hpf_hz=sidechain_hpf_hz,
                lpf_hz=sidechain_lpf_hz,
            ),
            floor_tracker.m_configure(sample_rate=sample_rate),
            detector.m_configure(
                sample_rate=sample_rate,
                mode=detect_mode,
                rms_window_ms=rms_window_ms,
            ),
            state_machine.m_configure_ballistics(
                sample_rate=sample_rate,
                attack_ms=attack_ms,
                hold_ms=hold_ms,
                release_ms=release_ms,
                floor_db=floor_db,
            ),
        )
        return all(configured)
    except Exception:
        return False
    finally:
        pass


def Gate_Run_Block(
    audio_buffer: np.ndarray,
    sanitized_buf: np.ndarray,
    sc_buf: np.ndarray,
    env_db_buf: np.ndarray,
    gain_buf: np.ndarray,
    out_buf: np.ndarray,
    sidechain_filter: GateSidechainFilter,
    detector: GateLevelDetector,
    floor_tracker: AmbientNoiseFloorTracker,
    calibrator: RoomNoiseCalibrator,
    state_machine: NoiseGateStateMachine,
    telemetry: NodeTelemetry,
    cfg: GateParameterConfig,
    auto_floor_margin: bool,
    detect_mode: GateDetectMode,
    sample_rate: int,
    sidechain_enabled: bool,
    delay_line: CircularDelayLine,
    delayed_buf: np.ndarray,
    delay_samples: int,
) -> tuple[float, float] | None:
    """Execute Noise Gate DSP block, populate telemetry, and return optional calibration result.

    A calibration that finished with this block is written to cfg before it is used.
    With delay_samples D > 0 the gain multiplies the input delayed by D (look-ahead /
    pre-open); D = 0 keeps the original zero-latency path bit-identical.
    """
    try:
        block_length = int(audio_buffer.shape[0])
        SampleSanitizer.s_SanitizeInto(audio_buffer, sanitized_buf)
        sidechain_filter.m_process_into(sanitized_buf, sc_buf, block_length)
        peak_env_db = detector.m_detect_dbfs_into(sc_buf, env_db_buf, block_length)
        amb_floor_db = floor_tracker.m_update_block(env_db_buf, block_length)
        calibrator.m_feed(env_db_buf, block_length)
        calibrated_pair = calibrator.m_take_thresholds()
        if calibrated_pair is not None:
            cfg.m_thresh_db, cfg.m_close_thresh_db = calibrated_pair
        active_thresh, active_close = cfg.m_thresh_db, cfg.m_get_effective_close_thresh_db()
        open_eff, close_eff = floor_tracker.m_compute_effective_thresholds(
            active_thresh, active_close, auto_floor_margin
        )
        end_state = state_machine.m_compute_gain_envelope(
            env_db_buf, open_eff, close_eff, gain_buf, block_length
        )
        if delay_samples > 0:
            delayed = delayed_buf[:block_length]
            delay_line.m_write_and_read(sanitized_buf[:block_length], delayed, delay_samples)
            np.multiply(delayed, gain_buf[:block_length], out=out_buf[:block_length])
        else:
            dry = sanitized_buf[:block_length]
            np.multiply(dry, gain_buf[:block_length], out=out_buf[:block_length])
        Gate_Publish_Telemetry(
            telemetry=telemetry,
            end_state=end_state,
            peak_env_db=peak_env_db,
            gain_linear=state_machine.m_get_current_gain(),
            thresh_db=active_thresh,
            eff_close_thresh_db=active_close,
            detect_mode=detect_mode,
            hold_rem_samples=state_machine.m_get_hold_remaining_samples(),
            sample_rate=sample_rate,
            is_open=state_machine.m_is_open(),
            amb_floor_db=amb_floor_db,
            open_eff=open_eff,
            close_eff=close_eff,
            is_calibrating=calibrator.m_is_running(),
            sidechain_enabled=sidechain_enabled,
        )
        return calibrated_pair
    except Exception as exc:
        raise RuntimeError(f"Gate block DSP failed: {exc}") from exc
    finally:
        pass

