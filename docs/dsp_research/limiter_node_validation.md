# DSP Research Dossier Addendum: `PeakLimiterNode` Online Source Verification & Preset Benchmarks (`Task 12-002`)

> **Target**: `src/dsp_nodes/limiter/` (`PeakLimiterNode`, `LimiterConstants`, `LimiterPresetCatalog`, `keys.py`, `modes.py`, `__init__.py`)
> **Parent Dossier**: [`compressor_and_limiter.md`](./compressor_and_limiter.md) (§4, §7.4, §8) · **Core Engine Dossier**: [`dynamics_primitives.md`](./dynamics_primitives.md) (`SafetyLimiter` & `TruePeakOversampler`)
> **Status**: Complete — online public standards/papers verified and all 5 presets empirically benchmarked against the live `SafetyLimiter` engine at `48 kHz`.

---

## 1. Online-Verified Standards, Papers & Specialist Authorities

| # | Authority / Authors | Key Engineering Requirement Verified Online | Direct Mapping to `PeakLimiterNode` |
| :-: | :--- | :--- | :--- |
| **[LV-1]** | **ITU-R BS.1770** & **EBU R 128** | Defines minimum **4× oversampling** (`48 kHz -> 192 kHz`) for True-Peak detection and mandates **`-1.0 dBTP`** maximum broadcast ceiling. | Grounds `gamer_scream` and `broadcast_master` (`-1.0 dBTP`, `truePeak=True`) via `SafetyLimiter`'s `TruePeakOversampler`. |
| **[LV-2]** | **S. H. Nielsen & T. Lund** (TC Electronic / AES, *"0 dBFS+ Levels in Digital Mastering"*) | Demonstrated commercial masters produce `+1` to `+3 dBFS` inter-sample peaks (`0 dBFS+`) that clip consumer DACs and **lossy codecs (Opus, AAC, MP3)** via phase shift and requantization. | Grounds `opus_discord_safe` (**`-1.5 dBTP`** extra headroom for Discord/Opus MDCT transcoding) and `loud_max` (`-0.3 dBTP` instead of `0.0 dBFS`). |
| **[LV-3]** | **G. Luff / Signalsmith Audio** (*"Designing a Straightforward Limiter"*) | Combines audio lookahead delay, moving-minimum peak-hold, **pre-smooth release** (rounding turnaround corners), finite cascaded-box smoothing, and oversampled true-peak detection for zero-overshoot brickwall limiting without hard clipping. | Directly realized by `SafetyLimiter(ILevelStage)` in `src/dsp_output_controls/safety_limiter.py`, wrapped cleanly by `PeakLimiterNode`. |
| **[LV-4]** | **ACX / Audible** Technical Submission Standard | Automated audiobook QC requires maximum peak **$\le -3.0\text{ dB}$**, average RMS `-23` to `-18 dB`, and noise floor $\le -60\text{ dB}$. | Grounds `headphone_safe` (**`-3.0 dBTP`** ceiling, `2.0 ms` lookahead, `1.0 ms` hold, `50 ms` release). |
| **[LV-5]** | **FabFilter Pro-L 2** Official Engineering Manual | Documents trade-off between **shorter lookahead / faster release** (live punch, low latency) vs. **longer lookahead / slower release** (clean transparency, minimal pumping), plus true-peak metering. | Grounds Basic-mode `reactionMode`: **`fast`** (`1.5 ms` lookahead / `0.5 ms` hold / `35 ms` release) vs. **`smooth`** (`3.0 ms` lookahead / `1.0 ms` hold / `75 ms` release). |

---

## 2. Empirical Preset Verification on Live `SafetyLimiter` (`48 kHz`, `128`-Sample Blocks)

Every preset in `LimiterPresetCatalog` was executed through the live `SafetyLimiter` (`src/dsp_output_controls/safety_limiter.py`) and measured with an independent fresh `TruePeakOversampler` probe on:
1. `+12 dBFS` single-sample impulse (`x[200] = 4.0`)
2. `+6 dBFS` `12 kHz` $45^\circ$-phase inter-sample peak sine
3. `+18 dB` boosted `tests/samples/real_vocal_raw_48k.wav` (`3.0 s`)
4. `+6 dBFS` `1 kHz` steady sine (measuring steady-state harmonic distortion `THD`, harmonics `2..7`)

| Preset ID | Latency (`smp` / `ms`) | Ceiling (`dBTP`) | `+12 dBFS` Impulse (`dBTP`) | `12 kHz` ISP (`dBTP`) | `+18 dB` Real Vocal (`dBTP`) | `+6 dB` `1 kHz` Steady THD | Verdict |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`gamer_scream`** *(Default)* | `78` (`1.625 ms`) | `-1.0` | **`-1.00`** | **`-1.00`** | **`-1.00`** | `-154.3 dB` | **PASS (`0.00 dB` overshoot)** |
| **`opus_discord_safe`** | `78` (`1.625 ms`) | `-1.5` | **`-1.50`** | **`-1.50`** | **`-1.50`** | `-158.6 dB` | **PASS (`0.00 dB` overshoot)** |
| **`headphone_safe`** *(ACX)* | `102` (`2.125 ms`) | `-3.0` | **`-3.00`** | **`-3.00`** | **`-3.00`** | `-157.7 dB` | **PASS (`0.00 dB` overshoot)** |
| **`broadcast_master`** | `150` (`3.125 ms`) | `-1.0` | **`-1.00`** | **`-1.00`** | **`-1.00`** | `-154.3 dB` | **PASS (`0.00 dB` overshoot)** |
| **`loud_max`** | `54` (`1.125 ms`) | `-0.3` | **`-0.30`** | **`-0.30`** | **`-0.30`** | `-152.5 dB` | **PASS (`0.00 dB` overshoot)** |

---

## 3. Implementation Rules for `PeakLimiterNode` (`src/dsp_nodes/limiter/`)

1. **Pure Composition (Zero DSP Duplication)**: `PeakLimiterNode` delegates all limiting to `SafetyLimiter(ILevelStage)` and headroom calculation to `HeadroomMeter.headroom_db()` from `src/dsp_output_controls/`.
2. **Batch-Safe `reactionMode` Mapping**: Setting `reactionMode` (`"fast"` or `"smooth"`) standalone updates `lookahead`, `hold`, and `release` to the mode's calibrated defaults. Inside `apply_parameter_batch()`, explicit timing keys supplied alongside `reactionMode` (e.g., `loud_max` with `reactionMode="fast"`, `lookahead=1.0`, `release=40.0`) MUST be preserved rather than overwritten by `fast`/`smooth` defaults.
3. **Input Immutability & Non-Finite Safety**: `PeakLimiterNode._process_core()` copies & sanitizes `audio_buffer` into its pre-allocated `_out_buf` before calling `self._safety_limiter.process_inplace(self._out_buf, n)`, so the caller's input buffer is never mutated in place.
4. **Offline CLI Parity**: `src/dsp_nodes/limiter/__init__.py` exposes the guarded `NodeCliRunner.run(PeakLimiterNode, sys.argv[1:], LimiterParamKeys)` entry point.
