"""Shared zero-allocation real-time DSP math, validation, smoothing, delay, STFT, and IIR primitives."""

import math
import numpy as np
from scipy import signal

from src.dsp.base import DspBaseConstants, ServiceResult, StatusCode


class DspPrimitiveConstants:
    """Numerical epsilons, smoothing bounds, STFT geometry, and validation messages."""

    EPSILON: float = 1e-12
    DB_DIVISOR: float = 20.0
    DB_BASE: float = 10.0
    DEFAULT_FLOOR_DB: float = DspBaseConstants.SILENCE_DBFS
    MIN_SMOOTH_MS: float = 0.0
    MAX_SMOOTH_MS: float = 50.0
    DEFAULT_SMOOTH_MS: float = 5.0
    SNAP_EPSILON: float = 1e-7
    MS_PER_SEC: float = 1000.0
    UNITY: float = 1.0
    ZERO: float = 0.0
    TWO_PI: float = 2.0 * math.pi
    HALF: float = 0.5
    COLA_DEFAULT_SCALE: float = 0.5
    DEFAULT_STFT_SIZE: int = 512
    DEFAULT_STFT_HOP: int = 128
    MIN_STFT_SIZE: int = 64
    DC_BLOCK_DEFAULT_HZ: float = 5.0
    MIN_DC_HZ: float = 1.0
    MAX_DC_HZ: float = 40.0
    DEFAULT_DELAY_BLOCK_CAPACITY: int = 1024
    DEFAULT_MAX_DELAY_SAMPLES: int = 12000
    DEFAULT_FRAMER_CAPACITY: int = 2048
    MIN_FRAMER_CAPACITY: int = 512
    MIN_HOP_SIZE: int = 16
    MSG_INVALID_FLOAT: str = "Expected a finite numeric value within allowed range"
    MSG_INVALID_BOOL: str = "Expected a strict boolean flag"
    MSG_INVALID_CHOICE: str = "Value is not one of the permitted options"


class DspUnitConverter:
    """Pure class-encapsulated dB/linear math, time-constant conversion, and zero-alloc sanitizing."""

    @classmethod
    def db_to_linear(cls, db: float) -> float:
        """Convert decibels to linear amplitude."""
        return float(
            DspPrimitiveConstants.DB_BASE ** (float(db) / DspPrimitiveConstants.DB_DIVISOR)
        )

    @classmethod
    def linear_to_db(
        cls,
        linear: float,
        floor_db: float = DspPrimitiveConstants.DEFAULT_FLOOR_DB,
    ) -> float:
        """Convert linear amplitude to decibels clamped by floor_db."""
        mag = max(abs(float(linear)), DspPrimitiveConstants.EPSILON)
        val = DspPrimitiveConstants.DB_DIVISOR * math.log10(mag)
        return float(val if val > floor_db else floor_db)

    @classmethod
    def time_ms_to_coeff(cls, ms: float, sample_rate: int) -> float:
        """Compute one-pole exponential smoothing coefficient alpha for ms time constant."""
        if ms <= DspPrimitiveConstants.ZERO or sample_rate <= 0:
            return DspPrimitiveConstants.ZERO
        tau_sec = float(ms) / DspPrimitiveConstants.MS_PER_SEC
        return float(math.exp(-DspPrimitiveConstants.UNITY / (float(sample_rate) * tau_sec)))

    @classmethod
    def sanitize_into(cls, src: np.ndarray, dst: np.ndarray) -> int:
        """Copy src into pre-allocated dst while scrubbing any NaN or Inf values to zero."""
        n = int(src.shape[0])
        if n <= 0:
            return 0
        src_view = src[:n]
        dst_view = dst[:n]
        finite_mask = np.isfinite(src_view)
        if bool(np.all(finite_mask)):
            np.copyto(dst_view, src_view, casting="unsafe")
            return 0
        scrubbed = n - int(np.count_nonzero(finite_mask))
        np.copyto(dst_view, src_view, casting="unsafe")
        dst_view[~finite_mask] = DspPrimitiveConstants.ZERO
        return scrubbed


class DspValueValidator:
    """Strict type-safe parameter validators rejecting booleans passed as numbers and NaN/Inf."""

    @classmethod
    def parse_finite_float(
        cls,
        val: object,
        lo: float,
        hi: float,
        err_msg: str = DspPrimitiveConstants.MSG_INVALID_FLOAT,
    ) -> ServiceResult[float]:
        """Validate numeric (non-bool), finite float within [lo, hi]."""
        if isinstance(val, bool) or not isinstance(val, (int, float)):
            return ServiceResult.err(err_msg, code=StatusCode.INVALID_PARAMETER)
        numeric = float(val)
        if not math.isfinite(numeric) or numeric < lo or numeric > hi:
            return ServiceResult.err(err_msg, code=StatusCode.INVALID_PARAMETER)
        return ServiceResult.ok(numeric)

    @classmethod
    def parse_bool(
        cls,
        val: object,
        err_msg: str = DspPrimitiveConstants.MSG_INVALID_BOOL,
    ) -> ServiceResult[bool]:
        """Validate strict Python boolean parameter."""
        if not isinstance(val, bool):
            return ServiceResult.err(err_msg, code=StatusCode.INVALID_PARAMETER)
        return ServiceResult.ok(val)

    @classmethod
    def parse_str_choice(
        cls,
        val: object,
        allowed: tuple[str, ...],
        err_msg: str = DspPrimitiveConstants.MSG_INVALID_CHOICE,
    ) -> ServiceResult[str]:
        """Validate case-exact/normalized string choice from allowed options."""
        if not isinstance(val, str):
            return ServiceResult.err(err_msg, code=StatusCode.INVALID_PARAMETER)
        stripped = val.strip()
        if stripped not in allowed:
            return ServiceResult.err(err_msg, code=StatusCode.INVALID_PARAMETER)
        return ServiceResult.ok(stripped)


class ParameterSmoother:
    """Zipper-free per-sample exponential smoother using vectorized C-level lfilter."""

    def __init__(
        self,
        initial_value: float = DspPrimitiveConstants.UNITY,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        smooth_ms: float = DspPrimitiveConstants.DEFAULT_SMOOTH_MS,
    ) -> None:
        self._sample_rate: int = sample_rate
        self._smooth_ms: float = float(smooth_ms)
        self._current: float = float(initial_value)
        self._target: float = float(initial_value)
        self._alpha: float = DspPrimitiveConstants.ZERO
        self._b: np.ndarray = np.array([DspPrimitiveConstants.UNITY], dtype=np.float64)
        self._a: np.ndarray = np.array([DspPrimitiveConstants.UNITY, DspPrimitiveConstants.ZERO], dtype=np.float64)
        self._zi: np.ndarray = np.zeros(1, dtype=np.float64)
        self._ones_scratch: np.ndarray = np.ones(
            DspPrimitiveConstants.DEFAULT_DELAY_BLOCK_CAPACITY,
            dtype=np.float64,
        )
        self.configure(sample_rate=sample_rate, smooth_ms=smooth_ms)

    def configure(self, sample_rate: int, smooth_ms: float) -> bool:
        """Update sample rate and smoothing time constant cleanly."""
        clamped_ms = max(
            DspPrimitiveConstants.MIN_SMOOTH_MS,
            min(DspPrimitiveConstants.MAX_SMOOTH_MS, float(smooth_ms)),
        )
        self._sample_rate = max(DspBaseConstants.MIN_SAMPLE_RATE, int(sample_rate))
        self._smooth_ms = clamped_ms
        self._alpha = DspUnitConverter.time_ms_to_coeff(clamped_ms, self._sample_rate)
        one_minus_alpha = DspPrimitiveConstants.UNITY - self._alpha
        self._b[0] = one_minus_alpha
        self._a[0] = DspPrimitiveConstants.UNITY
        self._a[1] = -self._alpha
        self._zi[0] = self._alpha * self._current
        return True

    def set_target(self, target: float, immediate: bool = False) -> bool:
        """Set target scalar value, optionally snapping current state immediately."""
        self._target = float(target)
        if immediate or self._smooth_ms <= DspPrimitiveConstants.ZERO:
            self._current = self._target
            self._zi[0] = self._alpha * self._current
        return True

    def get_current(self) -> float:
        """Return most recent smoothed output sample value."""
        return self._current

    def get_target(self) -> float:
        """Return target scalar value."""
        return self._target

    def get_smooth_ms(self) -> float:
        """Return configured smoothing time constant in milliseconds."""
        return self._smooth_ms

    def reset(self, value: float = DspPrimitiveConstants.UNITY) -> bool:
        """Reset current and target state immediately to value."""
        self._current = float(value)
        self._target = float(value)
        self._zi[0] = self._alpha * self._current
        return True

    def fill_ramp(self, dst: np.ndarray, count: int) -> bool:
        """Populate dst[:count] with smoothed per-sample gain/ceiling trajectory."""
        if count <= 0:
            return True
        if (
            self._smooth_ms <= DspPrimitiveConstants.ZERO
            or abs(self._current - self._target) <= DspPrimitiveConstants.SNAP_EPSILON
        ):
            self._current = self._target
            self._zi[0] = self._alpha * self._current
            dst[:count] = np.float32(self._target)
            return True

        if self._ones_scratch.shape[0] < count:
            self._ones_scratch = np.ones(count, dtype=np.float64)

        step_in = self._ones_scratch[:count] * self._target
        self._zi[0] = self._alpha * self._current
        ramp, zf = signal.lfilter(self._b, self._a, step_in, zi=self._zi)
        self._zi[0] = float(zf[0])
        self._current = float(ramp[count - 1])
        np.copyto(dst[:count], ramp, casting="unsafe")
        return True


class CircularDelayLine:
    """Pre-allocated circular ring delay buffer supporting bulk acoustic alignment."""

    def __init__(
        self,
        max_delay_samples: int = DspPrimitiveConstants.DEFAULT_MAX_DELAY_SAMPLES,
    ) -> None:
        self._max_delay: int = 0
        self._capacity: int = 0
        self._buf: np.ndarray = np.zeros(1, dtype=np.float32)
        self._write_pos: int = 0
        self.configure(max_delay_samples=max_delay_samples)

    def configure(self, max_delay_samples: int) -> bool:
        """Allocate circular storage covering max_delay_samples + block headroom."""
        clamped = max(1, int(max_delay_samples))
        self._max_delay = clamped
        self._capacity = clamped + DspPrimitiveConstants.DEFAULT_DELAY_BLOCK_CAPACITY
        self._buf = np.zeros(self._capacity, dtype=np.float32)
        self._write_pos = 0
        return True

    def get_max_delay_samples(self) -> int:
        """Return maximum supported delay in samples."""
        return self._max_delay

    def reset(self) -> bool:
        """Zero out ring memory and reset cursor."""
        self._buf.fill(DspPrimitiveConstants.ZERO)
        self._write_pos = 0
        return True

    def write_and_read(self, src: np.ndarray, dst: np.ndarray, delay_samples: int) -> int:
        """Write src[:n] and copy delayed signal (by delay_samples) into dst[:n]."""
        n = int(src.shape[0])
        if n <= 0:
            return 0
        if self._capacity < self._max_delay + n:
            old_cap = self._capacity
            new_cap = self._max_delay + n + DspPrimitiveConstants.DEFAULT_DELAY_BLOCK_CAPACITY
            grown = np.zeros(new_cap, dtype=np.float32)
            tail = min(old_cap, new_cap)
            for idx in range(tail):
                grown[idx] = self._buf[(self._write_pos - tail + idx) % old_cap]
            self._buf = grown
            self._capacity = new_cap
            self._write_pos = tail % new_cap

        # Write incoming block cleanly with wrap-around
        w_start = self._write_pos
        first = self._capacity - w_start
        if n <= first:
            self._buf[w_start : w_start + n] = src[:n]
        else:
            self._buf[w_start:] = src[:first]
            self._buf[: n - first] = src[first:n]

        d = max(0, min(self._max_delay, int(delay_samples)))
        r_start = (w_start - d) % self._capacity
        r_first = self._capacity - r_start
        if n <= r_first:
            np.copyto(dst[:n], self._buf[r_start : r_start + n], casting="unsafe")
        else:
            dst[:r_first] = self._buf[r_start:]
            dst[r_first:n] = self._buf[: n - r_first]

        self._write_pos = (w_start + n) % self._capacity
        return n


class DcBlockerFilter:
    """Reusable 1st-order Smith 5 Hz DC blocker maintaining float64 IIR state."""

    def __init__(
        self,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        cutoff_hz: float = DspPrimitiveConstants.DC_BLOCK_DEFAULT_HZ,
    ) -> None:
        self._sample_rate: int = sample_rate
        self._cutoff_hz: float = cutoff_hz
        self._b: np.ndarray = np.zeros(2, dtype=np.float64)
        self._a: np.ndarray = np.ones(2, dtype=np.float64)
        self._zi: np.ndarray = np.zeros(1, dtype=np.float64)
        self._dc_est: float = DspPrimitiveConstants.ZERO
        self.configure(sample_rate=sample_rate, cutoff_hz=cutoff_hz)

    def configure(
        self,
        sample_rate: int,
        cutoff_hz: float = DspPrimitiveConstants.DC_BLOCK_DEFAULT_HZ,
    ) -> bool:
        """Compute float64 Smith DC-blocker coefficients for sample_rate and cutoff_hz."""
        sr = max(DspBaseConstants.MIN_SAMPLE_RATE, int(sample_rate))
        fc = max(
            DspPrimitiveConstants.MIN_DC_HZ,
            min(DspPrimitiveConstants.MAX_DC_HZ, float(cutoff_hz)),
        )
        self._sample_rate = sr
        self._cutoff_hz = fc
        radius = math.exp(-DspPrimitiveConstants.TWO_PI * fc / float(sr))
        k_gain = DspPrimitiveConstants.HALF * (DspPrimitiveConstants.UNITY + radius)
        self._b[0] = k_gain
        self._b[1] = -k_gain
        self._a[0] = DspPrimitiveConstants.UNITY
        self._a[1] = -radius
        self.reset()
        return True

    def get_dc_estimate(self) -> float:
        """Return estimated removed DC offset from the most recent block."""
        return self._dc_est

    def reset(self) -> bool:
        """Zero out IIR delay register."""
        self._zi.fill(DspPrimitiveConstants.ZERO)
        self._dc_est = DspPrimitiveConstants.ZERO
        return True

    def process_into(self, src: np.ndarray, dst: np.ndarray) -> int:
        """Filter src[:n] in float64 precision and store float32 output into dst[:n]."""
        n = int(src.shape[0])
        if n <= 0:
            return 0
        src_f64 = np.asarray(src[:n], dtype=np.float64)
        filtered, zf = signal.lfilter(self._b, self._a, src_f64, zi=self._zi)
        self._zi[0] = float(zf[0])
        self._dc_est = float(np.mean(src_f64 - filtered))
        np.copyto(dst[:n], filtered, casting="unsafe")
        return n


class StftFrameProcessor:
    """Pre-allocated 512-pt sqrt-Hann STFT analyzer and 75%-overlap COLA synthesizer."""

    def __init__(
        self,
        fft_size: int = DspPrimitiveConstants.DEFAULT_STFT_SIZE,
        hop_size: int = DspPrimitiveConstants.DEFAULT_STFT_HOP,
    ) -> None:
        self._fft_size: int = fft_size
        self._hop_size: int = hop_size
        self._win: np.ndarray = np.ones(fft_size, dtype=np.float32)
        self._in_hist: np.ndarray = np.zeros(fft_size, dtype=np.float32)
        self._frame_buf: np.ndarray = np.zeros(fft_size, dtype=np.float32)
        self._ola_acc: np.ndarray = np.zeros(fft_size, dtype=np.float32)
        self._cola_inv_scale: float = DspPrimitiveConstants.COLA_DEFAULT_SCALE
        self.configure(fft_size=fft_size, hop_size=hop_size)

    def configure(
        self,
        fft_size: int = DspPrimitiveConstants.DEFAULT_STFT_SIZE,
        hop_size: int = DspPrimitiveConstants.DEFAULT_STFT_HOP,
    ) -> bool:
        """Configure periodic sqrt-Hann window and exact COLA normalization factor."""
        n_fft = max(DspPrimitiveConstants.MIN_STFT_SIZE, int(fft_size))
        hop = max(1, min(n_fft // 2, int(hop_size)))
        self._fft_size = n_fft
        self._hop_size = hop
        hann_periodic = np.hanning(n_fft + 1)[:-1]
        self._win = np.sqrt(np.maximum(DspPrimitiveConstants.ZERO, hann_periodic)).astype(np.float32)
        self._in_hist = np.zeros(n_fft, dtype=np.float32)
        self._frame_buf = np.zeros(n_fft, dtype=np.float32)
        self._ola_acc = np.zeros(n_fft, dtype=np.float32)

        # Compute exact periodic COLA sum across hops
        win_sq = hann_periodic.astype(np.float64)
        overlap_sum = np.zeros(hop, dtype=np.float64)
        for offset in range(0, n_fft, hop):
            overlap_sum += win_sq[offset : offset + hop]
        mean_cola = float(np.mean(overlap_sum))
        self._cola_inv_scale = (
            DspPrimitiveConstants.UNITY / mean_cola
            if mean_cola > DspPrimitiveConstants.EPSILON
            else DspPrimitiveConstants.COLA_DEFAULT_SCALE
        )
        return True

    def get_fft_size(self) -> int:
        """Return STFT frame size in samples."""
        return self._fft_size

    def get_hop_size(self) -> int:
        """Return hop increment in samples."""
        return self._hop_size

    def reset(self) -> bool:
        """Clear analysis history and OLA accumulator."""
        self._in_hist.fill(DspPrimitiveConstants.ZERO)
        self._frame_buf.fill(DspPrimitiveConstants.ZERO)
        self._ola_acc.fill(DspPrimitiveConstants.ZERO)
        return True

    def analyze_block(self, hop_in: np.ndarray) -> np.ndarray:
        """Slide hop_in into history window and compute complex rfft spectrum."""
        h = self._hop_size
        n_fft = self._fft_size
        keep = n_fft - h
        self._in_hist[:keep] = self._in_hist[h:]
        self._in_hist[keep:] = hop_in[:h]
        np.multiply(self._in_hist, self._win, out=self._frame_buf)
        return np.fft.rfft(self._frame_buf)

    def synthesize_block(self, spectrum: np.ndarray, hop_out: np.ndarray) -> int:
        """Inverse-FFT spectrum, window, overlap-add, and emit hop_size samples into hop_out."""
        h = self._hop_size
        n_fft = self._fft_size
        keep = n_fft - h
        frame_time = np.fft.irfft(spectrum, n=n_fft).astype(np.float32)
        np.multiply(frame_time, self._win, out=self._frame_buf)
        self._ola_acc += self._frame_buf
        np.multiply(self._ola_acc[:h], np.float32(self._cola_inv_scale), out=hop_out[:h])
        self._ola_acc[:keep] = self._ola_acc[h:]
        self._ola_acc[keep:] = DspPrimitiveConstants.ZERO
        return h


class BiquadSosCascade:
    """Float64 Direct Form II Transposed second-order section IIR cascade."""

    def __init__(self) -> None:
        self._sos: np.ndarray = np.empty((0, 6), dtype=np.float64)
        self._zi: np.ndarray = np.empty((0, 2), dtype=np.float64)
        self._sections: int = 0

    def set_sos(self, sos: np.ndarray) -> bool:
        """Update SOS coefficient matrix cleanly while preserving/sizing float64 state."""
        arr = np.asarray(sos, dtype=np.float64)
        if arr.ndim != 2 or arr.shape[1] != 6:
            return False
        sec = int(arr.shape[0])
        self._sos = arr.copy()
        if sec != self._sections:
            self._zi = np.zeros((sec, 2), dtype=np.float64)
            self._sections = sec
        return True

    def reset(self) -> bool:
        """Zero out DF2T section state registers."""
        if self._sections > 0:
            self._zi.fill(DspPrimitiveConstants.ZERO)
        return True

    def process_into(self, src: np.ndarray, dst: np.ndarray) -> int:
        """Run float64 sosfilt over src[:n] and store float32 output in dst[:n]."""
        n = int(src.shape[0])
        if n <= 0:
            return 0
        if self._sections <= 0:
            np.copyto(dst[:n], src[:n], casting="unsafe")
            return n
        out_f64, zf = signal.sosfilt(self._sos, np.asarray(src[:n], dtype=np.float64), zi=self._zi)
        self._zi[:, :] = zf
        np.copyto(dst[:n], out_f64, casting="unsafe")
        return n


class AudioHopFramer:
    """Zero-allocation dual-input/single-output circular FIFO framing arbitrary blocks to exact hops."""

    def __init__(
        self,
        hop_size: int = DspPrimitiveConstants.DEFAULT_STFT_HOP,
        capacity: int = DspPrimitiveConstants.DEFAULT_FRAMER_CAPACITY,
    ) -> None:
        self._hop_size: int = max(DspPrimitiveConstants.MIN_HOP_SIZE, int(hop_size))
        min_cap = max(DspPrimitiveConstants.MIN_FRAMER_CAPACITY, self._hop_size * 4, int(capacity))
        cap = 1 << (min_cap - 1).bit_length()
        self._capacity: int = cap
        self._mask: int = cap - 1
        self._in_a: np.ndarray = np.zeros(cap, dtype=np.float32)
        self._in_b: np.ndarray = np.zeros(cap, dtype=np.float32)
        self._out_fifo: np.ndarray = np.zeros(cap, dtype=np.float32)
        self._in_w: int = 0
        self._in_r: int = 0
        self._out_w: int = 0
        self._out_r: int = 0
        self.reset()

    def get_hop_size(self) -> int:
        """Return fixed processing hop size in samples."""
        return self._hop_size

    def get_input_queued(self) -> int:
        """Return unread samples queued in the input FIFOs."""
        return max(0, self._in_w - self._in_r)

    def get_output_queued(self) -> int:
        """Return unread samples queued in the output FIFO."""
        return max(0, self._out_w - self._out_r)

    def is_clean_aligned(self) -> bool:
        """Return True when input FIFO is empty and only initial hop priming remains."""
        return self.get_input_queued() == 0

    def reset(self) -> bool:
        """Clear input/output FIFOs and prime output FIFO with hop_size zero samples."""
        self._in_a.fill(DspPrimitiveConstants.ZERO)
        self._in_b.fill(DspPrimitiveConstants.ZERO)
        self._out_fifo.fill(DspPrimitiveConstants.ZERO)
        self._in_w = 0
        self._in_r = 0
        self._out_r = 0
        self._out_w = self._hop_size
        return True

    @classmethod
    def _ring_write(
        cls,
        buf: np.ndarray,
        mask: int,
        cap: int,
        write_pos: int,
        src: np.ndarray,
        count: int,
    ) -> int:
        idx = write_pos & mask
        first = cap - idx
        if count < first:
            first = count
        second = count - first
        np.copyto(buf[idx : idx + first], src[:first], casting="unsafe")
        if second > 0:
            np.copyto(buf[:second], src[first:count], casting="unsafe")
        return write_pos + count

    @classmethod
    def _ring_read(
        cls,
        buf: np.ndarray,
        mask: int,
        cap: int,
        read_pos: int,
        dst: np.ndarray,
        count: int,
    ) -> int:
        idx = read_pos & mask
        first = cap - idx
        if count < first:
            first = count
        second = count - first
        np.copyto(dst[:first], buf[idx : idx + first], casting="unsafe")
        if second > 0:
            np.copyto(dst[first:count], buf[:second], casting="unsafe")
        return read_pos + count

    def push_pair(self, sig_a: np.ndarray, sig_b: np.ndarray, count: int) -> int:
        """Enqueue count paired samples into internal circular input FIFOs without allocation."""
        n = min(int(count), int(sig_a.shape[0]), int(sig_b.shape[0]))
        if n <= 0:
            return 0
        free = self._capacity - self.get_input_queued()
        to_write = n if n <= free else free
        if to_write <= 0:
            return 0
        self._ring_write(self._in_a, self._mask, self._capacity, self._in_w, sig_a, to_write)
        self._in_w = self._ring_write(self._in_b, self._mask, self._capacity, self._in_w, sig_b, to_write)
        return to_write

    def has_hop(self) -> bool:
        """Return True when at least one complete hop_size frame is ready to pop."""
        return self.get_input_queued() >= self._hop_size

    def pop_hop_pair(self, dst_a: np.ndarray, dst_b: np.ndarray) -> bool:
        """Pop exact hop_size samples from both input FIFOs into dst_a[:hop], dst_b[:hop]."""
        if not self.has_hop():
            return False
        h = self._hop_size
        self._ring_read(self._in_a, self._mask, self._capacity, self._in_r, dst_a, h)
        self._in_r = self._ring_read(self._in_b, self._mask, self._capacity, self._in_r, dst_b, h)
        return True

    def push_output_hop(self, src_out: np.ndarray) -> int:
        """Push exact hop_size processed samples into the output FIFO."""
        h = min(self._hop_size, int(src_out.shape[0]))
        if h <= 0:
            return 0
        free = self._capacity - self.get_output_queued()
        to_write = h if h <= free else free
        if to_write <= 0:
            return 0
        self._out_w = self._ring_write(
            self._out_fifo, self._mask, self._capacity, self._out_w, src_out, to_write
        )
        return to_write

    def pop_output(self, dst_out: np.ndarray, count: int) -> int:
        """Pop count continuous output samples into dst_out[:count], zero-padding any underrun."""
        req = min(int(count), int(dst_out.shape[0]))
        if req <= 0:
            return 0
        avail = self.get_output_queued()
        to_read = req if req <= avail else avail
        if to_read > 0:
            self._out_r = self._ring_read(
                self._out_fifo, self._mask, self._capacity, self._out_r, dst_out, to_read
            )
        if to_read < req:
            dst_out[to_read:req] = DspPrimitiveConstants.ZERO
        return to_read


__all__ = [
    "DspPrimitiveConstants",
    "DspUnitConverter",
    "DspValueValidator",
    "ParameterSmoother",
    "CircularDelayLine",
    "DcBlockerFilter",
    "StftFrameProcessor",
    "BiquadSosCascade",
    "AudioHopFramer",
]
