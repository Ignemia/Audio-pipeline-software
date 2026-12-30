"""Stationarity-gated Minimum Statistics floor estimator (Martin 2001)."""

import numpy as np

from src.dsp_core import DspBaseConstants
from src.dsp_math import DspConstants, DspUnitConverter, OnePoleSmoother
from src.dsp_nodes.gate.gate_constants import GateConstants
from src.dsp_nodes.gate.start_noise_floor import StartNoiseFloor


class AmbientNoiseFloorTracker:
    """Stationarity-gated Minimum Statistics floor estimator with threshold guard."""

    def __init__(self, sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE) -> None:
        """Initialize the minimum-statistics ring buffer."""
        try:
            self.__m_sub_len: int = 1
            self.__m_prime_samples: int = 1
            self.__m_sub_ring: np.ndarray = np.full(
                GateConstants.FLOOR_SUBWIN_COUNT,
                GateConstants.FLOOR_INIT_DBFS,
                dtype=np.float64,
            )
            self.__m_median_work: np.ndarray = np.zeros_like(self.__m_sub_ring)
            self.__m_sub_idx: int = 0
            self.__m_sub_cnt: int = 0
            self.__m_cur_sub_min: float = DspConstants.ZERO
            self.__m_cur_sub_max: float = DspBaseConstants.SILENCE_DBFS
            self.__m_cur_sub_sum: float = DspConstants.ZERO
            self.__m_floor_dbfs: float = GateConstants.FLOOR_INIT_DBFS
            self.__m_initialized: bool = False
            self.__m_is_first_window: bool = True
            self.__m_start: StartNoiseFloor = StartNoiseFloor(sample_rate)
            self.__m_seen_active_samples: int = 0

            if not self.m_configure(sample_rate=sample_rate):
                raise RuntimeError("Failed configuring AmbientNoiseFloorTracker")
        except Exception as exc:
            raise RuntimeError(f"Failed initializing AmbientNoiseFloorTracker: {exc}") from exc
        finally:
            pass

    def m_configure(self, sample_rate: int) -> bool:
        """Update sub-window lengths and startup guard for sample_rate."""
        try:
            rate_hz = max(DspBaseConstants.MIN_SAMPLE_RATE, sample_rate)
            self.__m_sub_len = max(
                1, DspUnitConverter.s_MsToSamples(GateConstants.FLOOR_SUBWIN_MS, rate_hz)
            )
            self.__m_prime_samples = max(
                1, DspUnitConverter.s_MsToSamples(GateConstants.FLOOR_STARTUP_PRIME_MS, rate_hz)
            )
            return self.__m_start.m_configure(rate_hz)
        except Exception:
            return False
        finally:
            pass

    def m_reset(self) -> bool:
        """Reset the minimum-statistics ring and the ambient floor estimate."""
        try:
            self.__m_sub_ring.fill(GateConstants.FLOOR_INIT_DBFS)
            self.__m_sub_idx = 0
            self.__m_sub_cnt = 0
            self.__m_cur_sub_min = DspConstants.ZERO
            self.__m_cur_sub_max = DspBaseConstants.SILENCE_DBFS
            self.__m_cur_sub_sum = DspConstants.ZERO
            self.__m_floor_dbfs = GateConstants.FLOOR_INIT_DBFS
            self.__m_initialized = False
            self.__m_is_first_window = True
            self.__m_seen_active_samples = 0
            return self.__m_start.m_reset()
        except Exception:
            return False
        finally:
            pass

    def __m_take_start_floor(self) -> bool:
        """Use the lowest short level as the floor: what was heard at the start is no noise."""
        try:
            self.__m_start.m_set_active(True)
            self.__m_floor_dbfs = self.__m_start.m_get_floor_dbfs(self.__m_is_first_window)
            self.__m_sub_ring.fill(self.__m_floor_dbfs)
            return True
        except Exception as exc:
            raise RuntimeError(f"Noise floor at the start failed: {exc}") from exc
        finally:
            pass

    def __m_end_window_at_start(self, is_steady: bool) -> bool:
        """Keep the level heard at the start only when the first window is steady."""
        try:
            was_first = self.__m_is_first_window
            self.__m_is_first_window = False
            if is_steady:
                self.__m_start.m_set_active(False)
            elif was_first and self.__m_floor_dbfs > GateConstants.FLOOR_INIT_DBFS:
                self.__m_take_start_floor()
            return True
        except Exception as exc:
            raise RuntimeError(f"Noise floor start check failed: {exc}") from exc
        finally:
            pass

    def __m_advance_subwindow(
        self, blk_mean: float, blk_min: float, blk_max: float, count: int
    ) -> bool:
        """Accumulate block summary into active subwindow and update stationary floor."""
        try:
            self.__m_cur_sub_min = min(self.__m_cur_sub_min, blk_min)
            self.__m_cur_sub_max = max(self.__m_cur_sub_max, blk_max)
            self.__m_cur_sub_sum += blk_mean * float(count)
            self.__m_sub_cnt += count
            if self.__m_start.m_add_block(blk_mean, count) and self.__m_start.m_is_active():
                self.__m_take_start_floor()
            if self.__m_sub_cnt < self.__m_sub_len:
                return True

            sub_mean = self.__m_cur_sub_sum / float(max(1, self.__m_sub_cnt))
            spread = self.__m_cur_sub_max - self.__m_cur_sub_min
            is_steady = (
                spread < GateConstants.FLOOR_STATIONARY_SPREAD_MAX_DB
                and sub_mean <= GateConstants.FLOOR_STATIONARY_CEILING_DBFS
            )
            self.__m_end_window_at_start(is_steady)
            if is_steady:
                self.__m_sub_ring[self.__m_sub_idx] = sub_mean
                self.__m_sub_idx = (self.__m_sub_idx + 1) % GateConstants.FLOOR_SUBWIN_COUNT
                np.copyto(self.__m_median_work, self.__m_sub_ring)  # the ring keeps its order
                target = min(
                    GateConstants.FLOOR_STATIONARY_CEILING_DBFS,
                    float(np.median(self.__m_median_work, overwrite_input=True)),
                )
                self.__m_floor_dbfs = OnePoleSmoother.s_BlendRiseFall(
                    self.__m_floor_dbfs,
                    target,
                    rising=GateConstants.FLOOR_UP_SMOOTH,
                    falling=GateConstants.FLOOR_DOWN_SMOOTH,
                    tie_rises=True,
                )
            elif sub_mean < self.__m_floor_dbfs:
                alpha_v = GateConstants.FLOOR_VALLEY_SMOOTH
                self.__m_floor_dbfs = OnePoleSmoother.s_Blend(
                    self.__m_floor_dbfs, sub_mean, alpha_v
                )

            self.__m_sub_cnt = 0
            self.__m_cur_sub_min = DspConstants.ZERO
            self.__m_cur_sub_max = DspBaseConstants.SILENCE_DBFS
            self.__m_cur_sub_sum = DspConstants.ZERO
            return True
        except Exception as exc:
            raise RuntimeError(f"Noise floor window failed: {exc}") from exc
        finally:
            pass

    def m_update_block(self, env_db: np.ndarray, count: int) -> float:
        """Track the stationary ambient noise floor."""
        try:
            if count <= 0:
                return self.__m_floor_dbfs
            env_view = env_db[:count]
            blk_mean = float(np.mean(env_view))
            blk_min = float(np.min(env_view))
            blk_max = float(np.max(env_view))

            if blk_mean > GateConstants.FLOOR_ACTIVE_SIGNAL_DBFS:
                self.__m_seen_active_samples += count
                if not self.__m_initialized:
                    if self.__m_seen_active_samples >= self.__m_prime_samples:
                        self.__m_floor_dbfs = min(
                            GateConstants.FLOOR_STATIONARY_CEILING_DBFS, blk_mean
                        )
                        self.__m_sub_ring.fill(self.__m_floor_dbfs)
                        self.__m_initialized = True
                        if blk_mean > GateConstants.FLOOR_STATIONARY_CEILING_DBFS:
                            self.__m_take_start_floor()  # too loud for noise: a voice
                    else:
                        self.__m_floor_dbfs = min(
                            GateConstants.FLOOR_STATIONARY_CEILING_DBFS, blk_max
                        )
                else:
                    self.__m_advance_subwindow(blk_mean, blk_min, blk_max, count)
            return self.__m_floor_dbfs
        except Exception as exc:
            raise RuntimeError(f"AmbientNoiseFloorTracker update failed: {exc}") from exc
        finally:
            pass

    def m_compute_effective_thresholds(
        self,
        user_open_db: float,
        user_close_db: float,
        auto_margin: bool,
        crest_db: float = DspConstants.ZERO,
    ) -> tuple[float, float]:
        """Compute hysteresis thresholds guarded against stationary noise latch-up.

        user_close_db is at most user_open_db, as GateSettings gives it.
        crest_db: how far the detector of the gate reads noise above its RMS level.
        """
        try:
            if not auto_margin or self.__m_seen_active_samples <= 0:
                return (float(user_open_db), float(user_close_db))

            noise_db = self.__m_floor_dbfs + crest_db
            t_open = max(
                float(user_open_db),
                noise_db + GateConstants.FLOOR_OPEN_MARGIN_DB,
            )
            t_open = DspUnitConverter.s_Clamp(
                t_open, GateConstants.MIN_THRESH_DB, GateConstants.MAX_THRESH_DB
            )
            t_close_floor = noise_db + GateConstants.FLOOR_CLOSE_MARGIN_DB
            t_close = min(
                t_open - GateConstants.FLOOR_MIN_HYST_GAP_DB,
                max(float(user_close_db), t_close_floor),
            )
            t_close = DspUnitConverter.s_Clamp(t_close, GateConstants.MIN_THRESH_DB, t_open)
            return (t_open, t_close)
        except Exception as exc:
            raise RuntimeError(f"Gate threshold guard failed: {exc}") from exc
        finally:
            pass
