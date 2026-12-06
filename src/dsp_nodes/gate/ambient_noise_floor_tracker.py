"""GATE ambient noise floor tracker."""

import numpy as np

from src.dsp_core import (
    DspBaseConstants,
)
from src.dsp_math import DspConstants
from src.dsp_nodes.gate.constants import GateConstants


class AmbientNoiseFloorTracker:
    """Stationarity-gated Minimum Statistics floor estimator (Martin 2001) & 1.5 s room calibrator.
    """

    def __init__(self, sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE) -> None:
        self.m_sample_rate: int = sample_rate
        self._sub_len: int = 1
        self._prime_samples: int = 1
        self._sub_ring: np.ndarray = np.full(
            GateConstants.FLOOR_SUBWIN_COUNT,
            GateConstants.FLOOR_INIT_DBFS,
            dtype=np.float64,
        )
        self._sub_idx: int = 0
        self._sub_cnt: int = 0
        self._cur_sub_min: float = DspConstants.ZERO
        self._cur_sub_max: float = DspBaseConstants.SILENCE_DBFS
        self._cur_sub_sum: float = DspConstants.ZERO
        self._cur_sub_n: int = 0
        self._floor_dbfs: float = GateConstants.FLOOR_INIT_DBFS
        self._initialized: bool = False
        self._seen_active_samples: int = 0

        self._calibrating: bool = False
        self._cal_target_samples: int = 0
        self._cal_samples_collected: int = 0
        self._cal_buf: np.ndarray = np.zeros(GateConstants.CAL_MAX_BLOCKS, dtype=np.float32)
        self._cal_count: int = 0
        self._cal_result: tuple[float, float] | None = None
        self.configure(sample_rate=sample_rate)

    def configure(self, sample_rate: int) -> bool:
        """Update sub-window lengths and startup guard cleanly for sample_rate."""
        sr = max(DspBaseConstants.MIN_SAMPLE_RATE, sample_rate)
        self.m_sample_rate = sr
        self._sub_len = max(
            1,
            round(GateConstants.FLOOR_SUBWIN_MS * float(sr) / DspConstants.MS_PER_SEC),
        )
        self._prime_samples = max(
            1,
            round(GateConstants.FLOOR_STARTUP_PRIME_MS * float(sr) / DspConstants.MS_PER_SEC),
        )
        return True

    def reset(self) -> bool:
        """Reset minimum-statistics ring, ambient floor estimate, and pending calibration."""
        self._sub_ring.fill(GateConstants.FLOOR_INIT_DBFS)
        self._sub_idx = 0
        self._sub_cnt = 0
        self._cur_sub_min = DspConstants.ZERO
        self._cur_sub_max = DspBaseConstants.SILENCE_DBFS
        self._cur_sub_sum = DspConstants.ZERO
        self._cur_sub_n = 0
        self._floor_dbfs = GateConstants.FLOOR_INIT_DBFS
        self._initialized = False
        self._seen_active_samples = 0
        self._calibrating = False
        self._cal_target_samples = 0
        self._cal_samples_collected = 0
        self._cal_count = 0
        self._cal_result = None
        return True

    def m_start_calibration(self, duration_ms: float = GateConstants.CAL_DEFAULT_MS) -> bool:
        """Begin non-blocking room-floor P95 calibration over duration_ms on audio thread."""
        dur = max(GateConstants.CAL_MIN_MS, min(GateConstants.CAL_MAX_MS, float(duration_ms)))
        self._cal_target_samples = max(
            1,
            round((dur / DspConstants.MS_PER_SEC) * float(self.m_sample_rate)),
        )
        self._cal_samples_collected = 0
        self._cal_count = 0
        self._cal_result = None
        self._calibrating = True
        return True

    def is_calibrating(self) -> bool:
        """Return True while audio-thread room calibration window is still collecting samples."""
        return self._calibrating

    def consume_calibrated_thresholds(self) -> tuple[float, float] | None:
        """Return and clear calibrated (open_db, close_db) pair once calibration finishes."""
        res = self._cal_result
        if res is not None:
            self._cal_result = None
        return res

    def get_floor_dbfs(self) -> float:
        """Return currently tracked stationary ambient noise floor in dBFS."""
        return self._floor_dbfs

    def _finish_calibration_block(self) -> bool:
        """Compute calibrated open/close thresholds from pre-allocated P95 block stats."""
        if self._cal_count <= 0:
            self._calibrating = False
            return False
        p95_overall = float(
            np.percentile(self._cal_buf[: self._cal_count], GateConstants.CAL_PERCENTILE)
        )
        open_cal = round(
            max(
                GateConstants.MIN_THRESH_DB,
                min(GateConstants.MAX_THRESH_DB, p95_overall + GateConstants.CAL_OPEN_OFFSET_DB),
            ),
            1,
        )
        close_cal = round(
            max(
                GateConstants.MIN_THRESH_DB,
                min(open_cal, p95_overall + GateConstants.CAL_CLOSE_OFFSET_DB),
            ),
            1,
        )
        self._cal_result = (open_cal, close_cal)
        self._calibrating = False
        return True

    def update_block(self, env_db: np.ndarray, count: int) -> float:
        """Track stationary ambient noise floor and advance optional calibration without allocation.
        """
        if count <= 0:
            return self._floor_dbfs

        env_view = env_db[:count]
        blk_mean = float(np.mean(env_view))
        blk_min = float(np.min(env_view))
        blk_max = float(np.max(env_view))

        if self._calibrating:
            if self._cal_count < GateConstants.CAL_MAX_BLOCKS:
                blk_p95 = float(np.percentile(env_view, GateConstants.CAL_PERCENTILE))
                self._cal_buf[self._cal_count] = np.float32(blk_p95)
                self._cal_count += 1
            self._cal_samples_collected += count
            if (
                self._cal_samples_collected >= self._cal_target_samples
                or self._cal_count >= GateConstants.CAL_MAX_BLOCKS
            ):
                self._finish_calibration_block()

        if blk_mean > GateConstants.FLOOR_ACTIVE_SIGNAL_DBFS:
            self._seen_active_samples += count
            if not self._initialized:
                if self._seen_active_samples >= self._prime_samples:
                    self._floor_dbfs = min(GateConstants.FLOOR_STATIONARY_CEILING_DBFS, blk_mean)
                    self._sub_ring.fill(self._floor_dbfs)
                    self._initialized = True
                else:
                    self._floor_dbfs = min(GateConstants.FLOOR_STATIONARY_CEILING_DBFS, blk_max)
            else:
                if blk_min < self._cur_sub_min:
                    self._cur_sub_min = blk_min
                if blk_max > self._cur_sub_max:
                    self._cur_sub_max = blk_max
                self._cur_sub_sum += blk_mean * float(count)
                self._cur_sub_n += count
                self._sub_cnt += count

                if self._sub_cnt >= self._sub_len:
                    sub_mean = self._cur_sub_sum / float(max(1, self._cur_sub_n))
                    spread = self._cur_sub_max - self._cur_sub_min
                    if (
                        spread < GateConstants.FLOOR_STATIONARY_SPREAD_MAX_DB
                        and sub_mean <= GateConstants.FLOOR_STATIONARY_CEILING_DBFS
                    ):
                        self._sub_ring[self._sub_idx] = sub_mean
                        self._sub_idx = (self._sub_idx + 1) % GateConstants.FLOOR_SUBWIN_COUNT
                        target = min(
                            GateConstants.FLOOR_STATIONARY_CEILING_DBFS,
                            float(np.median(self._sub_ring)),
                        )
                        alpha = (
                            GateConstants.FLOOR_DOWN_SMOOTH
                            if target < self._floor_dbfs
                            else GateConstants.FLOOR_UP_SMOOTH
                        )
                        self._floor_dbfs = (
                            alpha * self._floor_dbfs + (DspConstants.UNITY - alpha) * target
                        )
                    elif sub_mean < self._floor_dbfs:
                        alpha_v = GateConstants.FLOOR_VALLEY_SMOOTH
                        self._floor_dbfs = (
                            alpha_v * self._floor_dbfs + (DspConstants.UNITY - alpha_v) * sub_mean
                        )

                    self._sub_cnt = 0
                    self._cur_sub_min = DspConstants.ZERO
                    self._cur_sub_max = DspBaseConstants.SILENCE_DBFS
                    self._cur_sub_sum = DspConstants.ZERO
                    self._cur_sub_n = 0

        return self._floor_dbfs

    def compute_effective_thresholds(
        self,
        user_open_db: float,
        user_close_db: float,
        auto_margin: bool,
    ) -> tuple[float, float]:
        """Compute hysteresis thresholds guarded against stationary noise latch-up."""
        base_close = user_open_db if user_open_db < user_close_db else user_close_db
        if not auto_margin or self._seen_active_samples <= 0:
            return (float(user_open_db), float(base_close))

        t_open = max(
            float(user_open_db),
            self._floor_dbfs + GateConstants.FLOOR_OPEN_MARGIN_DB,
        )
        t_open = max(GateConstants.MIN_THRESH_DB, min(GateConstants.MAX_THRESH_DB, t_open))
        t_close_floor = self._floor_dbfs + GateConstants.FLOOR_CLOSE_MARGIN_DB
        t_close = min(
            t_open - GateConstants.FLOOR_MIN_HYST_GAP_DB,
            max(float(base_close), t_close_floor),
        )
        t_close = max(GateConstants.MIN_THRESH_DB, min(t_open, t_close))
        return (t_open, t_close)
