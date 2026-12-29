"""Stationarity-gated Minimum Statistics floor estimator (Martin 2001) & calibrator."""

import numpy as np

from src.dsp_core import DspBaseConstants
from src.dsp_math import DspConstants, DspUnitConverter, OnePoleSmoother
from src.dsp_nodes.gate.gate_constants import GateConstants


class AmbientNoiseFloorTracker:
    """Stationarity-gated Minimum Statistics floor estimator & timed room calibrator."""

    def __init__(self, sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE) -> None:
        """Initialize minimum-statistics ring buffer and room calibration state."""
        try:
            self.m_sample_rate: int = sample_rate
            self.__m_sub_len: int = 1
            self.__m_prime_samples: int = 1
            self.__m_sub_ring: np.ndarray = np.full(
                GateConstants.FLOOR_SUBWIN_COUNT,
                GateConstants.FLOOR_INIT_DBFS,
                dtype=np.float64,
            )
            self.__m_sub_idx: int = 0
            self.__m_sub_cnt: int = 0
            self.__m_cur_sub_min: float = DspConstants.ZERO
            self.__m_cur_sub_max: float = DspBaseConstants.SILENCE_DBFS
            self.__m_cur_sub_sum: float = DspConstants.ZERO
            self.__m_cur_sub_n: int = 0
            self.__m_floor_dbfs: float = GateConstants.FLOOR_INIT_DBFS
            self.__m_initialized: bool = False
            self.__m_seen_active_samples: int = 0

            self.__m_calibrating: bool = False
            self.__m_cal_target_samples: int = 0
            self.__m_cal_samples_collected: int = 0
            self.__m_cal_buf: np.ndarray = np.zeros(
                GateConstants.CAL_MAX_BLOCKS, dtype=np.float32
            )
            self.__m_cal_count: int = 0
            self.__m_cal_result: tuple[float, float] | None = None
            if not self.m_configure(sample_rate=sample_rate):
                raise RuntimeError("Failed configuring AmbientNoiseFloorTracker")
        except Exception as exc:
            raise RuntimeError(f"Failed initializing AmbientNoiseFloorTracker: {exc}") from exc
        finally:
            pass

    def m_configure(self, sample_rate: int) -> bool:
        """Update sub-window lengths and startup guard for sample_rate."""
        try:
            sr = max(DspBaseConstants.MIN_SAMPLE_RATE, sample_rate)
            self.m_sample_rate = sr
            self.__m_sub_len = max(
                1, DspUnitConverter.s_MsToSamples(GateConstants.FLOOR_SUBWIN_MS, sr)
            )
            self.__m_prime_samples = max(
                1, DspUnitConverter.s_MsToSamples(GateConstants.FLOOR_STARTUP_PRIME_MS, sr)
            )
            return True
        except Exception:
            return False
        finally:
            pass

    def m_reset(self) -> bool:
        """Reset minimum-statistics ring, ambient floor estimate, and pending calibration."""
        try:
            self.__m_sub_ring.fill(GateConstants.FLOOR_INIT_DBFS)
            self.__m_sub_idx = 0
            self.__m_sub_cnt = 0
            self.__m_cur_sub_min = DspConstants.ZERO
            self.__m_cur_sub_max = DspBaseConstants.SILENCE_DBFS
            self.__m_cur_sub_sum = DspConstants.ZERO
            self.__m_cur_sub_n = 0
            self.__m_floor_dbfs = GateConstants.FLOOR_INIT_DBFS
            self.__m_initialized = False
            self.__m_seen_active_samples = 0
            self.__m_calibrating = False
            self.__m_cal_target_samples = 0
            self.__m_cal_samples_collected = 0
            self.__m_cal_count = 0
            self.__m_cal_result = None
            return True
        except Exception:
            return False
        finally:
            pass

    def m_start_calibration(self, duration_ms: float = GateConstants.CAL_DEFAULT_MS) -> bool:
        """Begin non-blocking room-floor P95 calibration over duration_ms on audio thread."""
        try:
            dur = DspUnitConverter.s_Clamp(
                float(duration_ms), GateConstants.CAL_MIN_MS, GateConstants.CAL_MAX_MS
            )
            self.__m_cal_target_samples = max(
                1, DspUnitConverter.s_MsToSamples(dur, self.m_sample_rate)
            )
            self.__m_cal_samples_collected = 0
            self.__m_cal_count = 0
            self.__m_cal_result = None
            self.__m_calibrating = True
            return True
        except Exception:
            return False
        finally:
            pass

    def m_is_calibrating(self) -> bool:
        """Return True while audio-thread room calibration window is collecting samples."""
        try:
            return self.__m_calibrating
        except Exception:
            return False
        finally:
            pass

    def m_consume_calibrated_thresholds(self) -> tuple[float, float] | None:
        """Return and clear calibrated (open_db, close_db) pair once calibration finishes."""
        try:
            res = self.__m_cal_result
            if res is not None:
                self.__m_cal_result = None
            return res
        except Exception:
            return None
        finally:
            pass

    def m_get_floor_dbfs(self) -> float:
        """Return currently tracked stationary ambient noise floor in dBFS."""
        try:
            return self.__m_floor_dbfs
        except Exception:
            return GateConstants.FLOOR_INIT_DBFS
        finally:
            pass

    def __m_finish_calibration_block(self) -> bool:
        """Compute calibrated open/close thresholds from pre-allocated P95 block stats."""
        try:
            if self.__m_cal_count <= 0:
                self.__m_calibrating = False
                return False
            p95_overall = float(
                np.percentile(self.__m_cal_buf[: self.__m_cal_count], GateConstants.CAL_PERCENTILE)
            )
            open_cal = round(
                DspUnitConverter.s_Clamp(
                    p95_overall + GateConstants.CAL_OPEN_OFFSET_DB,
                    GateConstants.MIN_THRESH_DB,
                    GateConstants.MAX_THRESH_DB,
                ),
                GateConstants.CAL_DECIMALS,
            )
            close_cal = round(
                DspUnitConverter.s_Clamp(
                    p95_overall + GateConstants.CAL_CLOSE_OFFSET_DB,
                    GateConstants.MIN_THRESH_DB,
                    open_cal,
                ),
                GateConstants.CAL_DECIMALS,
            )
            self.__m_cal_result = (open_cal, close_cal)
            self.__m_calibrating = False
            return True
        except Exception:
            self.__m_calibrating = False
            return False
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
            self.__m_cur_sub_n += count
            self.__m_sub_cnt += count
            if self.__m_sub_cnt < self.__m_sub_len:
                return True

            sub_mean = self.__m_cur_sub_sum / float(max(1, self.__m_cur_sub_n))
            spread = self.__m_cur_sub_max - self.__m_cur_sub_min
            if (
                spread < GateConstants.FLOOR_STATIONARY_SPREAD_MAX_DB
                and sub_mean <= GateConstants.FLOOR_STATIONARY_CEILING_DBFS
            ):
                self.__m_sub_ring[self.__m_sub_idx] = sub_mean
                self.__m_sub_idx = (self.__m_sub_idx + 1) % GateConstants.FLOOR_SUBWIN_COUNT
                target = min(
                    GateConstants.FLOOR_STATIONARY_CEILING_DBFS,
                    float(np.median(self.__m_sub_ring)),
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
            self.__m_cur_sub_n = 0
            return True
        except Exception:
            return False
        finally:
            pass

    def m_update_block(self, env_db: np.ndarray, count: int) -> float:
        """Track stationary ambient noise floor and advance optional calibration."""
        try:
            if count <= 0:
                return self.__m_floor_dbfs
            env_view = env_db[:count]
            blk_mean = float(np.mean(env_view))
            blk_min = float(np.min(env_view))
            blk_max = float(np.max(env_view))

            if self.__m_calibrating:
                if self.__m_cal_count < GateConstants.CAL_MAX_BLOCKS:
                    blk_p95 = float(np.percentile(env_view, GateConstants.CAL_PERCENTILE))
                    self.__m_cal_buf[self.__m_cal_count] = np.float32(blk_p95)
                    self.__m_cal_count += 1
                self.__m_cal_samples_collected += count
                if (
                    self.__m_cal_samples_collected >= self.__m_cal_target_samples
                    or self.__m_cal_count >= GateConstants.CAL_MAX_BLOCKS
                ):
                    self.__m_finish_calibration_block()

            if blk_mean > GateConstants.FLOOR_ACTIVE_SIGNAL_DBFS:
                self.__m_seen_active_samples += count
                if not self.__m_initialized:
                    if self.__m_seen_active_samples >= self.__m_prime_samples:
                        self.__m_floor_dbfs = min(
                            GateConstants.FLOOR_STATIONARY_CEILING_DBFS, blk_mean
                        )
                        self.__m_sub_ring.fill(self.__m_floor_dbfs)
                        self.__m_initialized = True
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
    ) -> tuple[float, float]:
        """Compute hysteresis thresholds guarded against stationary noise latch-up."""
        try:
            base_close = user_open_db if user_open_db < user_close_db else user_close_db
            if not auto_margin or self.__m_seen_active_samples <= 0:
                return (float(user_open_db), float(base_close))

            t_open = max(
                float(user_open_db),
                self.__m_floor_dbfs + GateConstants.FLOOR_OPEN_MARGIN_DB,
            )
            t_open = DspUnitConverter.s_Clamp(
                t_open, GateConstants.MIN_THRESH_DB, GateConstants.MAX_THRESH_DB
            )
            t_close_floor = self.__m_floor_dbfs + GateConstants.FLOOR_CLOSE_MARGIN_DB
            t_close = min(
                t_open - GateConstants.FLOOR_MIN_HYST_GAP_DB,
                max(float(base_close), t_close_floor),
            )
            t_close = DspUnitConverter.s_Clamp(t_close, GateConstants.MIN_THRESH_DB, t_open)
            return (t_open, t_close)
        except Exception:
            base = min(float(user_open_db), float(user_close_db))
            return (float(user_open_db), base)
        finally:
            pass
