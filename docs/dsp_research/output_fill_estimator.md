# DSP Research Dossier: Sawtooth-Free Fill Estimate for the Output ASRC (KD-010)

Extends [`loopback_clock_sync.md`](./loopback_clock_sync.md) §3.4 to the producer-side output ASRC of Task 21-002A (`HardwareOutputStreamService`, `FillLevelDriftController`).

## 1. Verified Bibliography

| Key | Source | Link |
| :--- | :--- | :--- |
| **[LB-5]** | F. Adriaensen (2012), *Controlling Adaptive Resampling*, LAC 2012 | [kokkinizita.linuxaudio.org/papers/adapt-resamp.pdf](https://kokkinizita.linuxaudio.org/papers/adapt-resamp.pdf) |
| **[LB-4]** | F. Adriaensen (2005), *Using a DLL to Filter Time*, LAC 2005 | [kokkinizita.linuxaudio.org/papers/usingdll.pdf](https://kokkinizita.linuxaudio.org/papers/usingdll.pdf) |
| **[PA-T]** | PortAudio `PaStreamCallbackTimeInfo` | [portaudio.com/docs/v19-doxydocs/structPaStreamCallbackTimeInfo.html](https://www.portaudio.com/docs/v19-doxydocs/structPaStreamCallbackTimeInfo.html) |
| **[PY-PC]** | Python `time.perf_counter` | [docs.python.org/3/library/time.html#time.perf_counter](https://docs.python.org/3/library/time.html#time.perf_counter) |
| **[SEQ]** | Linux kernel seqlocks | [kernel.org/doc/html/latest/locking/seqlock.html](https://www.kernel.org/doc/html/latest/locking/seqlock.html) |

## 2. Mathematical Foundations

The device callback drains $N$ frames at time $t_r$ every $N/f_s$ seconds. The producer (DSP worker) samples the raw fill $L$ at time $t$. Modelling the read as continuous consumption over the following period gives the sawtooth-free estimate **[LB-5]**:

$$\varphi = \operatorname{clamp}\!\left(\frac{t - t_r}{N / f_s},\; 0,\; 1.5\right), \qquad \hat L = L + \left(\tfrac12 - \varphi\right) N$$

- The ½ centring makes the mean of $\hat L$ over one period equal to the mean of $L$, so the target fill and the priming level of `loopback_clock_sync.md` §4 keep their meaning. The target is the longer of one block and `TARGET_FILL_MS` = 40 ms. It was 20 ms until `KD-070`: then a single block more than about 15 ms late emptied the ring (40 ms is the maintainer's approved project choice; all of it is delay).
- The clamp at 1.5 periods bounds the correction when a callback is late; before the first read ($N = 0$) the raw fill is used.
- $\hat L$ replaces $L$ as the input of the existing PI law (EMA 0.2 s, $k_p = \sqrt2\,\omega_n/f_s$, $k_i = \omega_n^2/f_s$, 0.25 → 0.05 Hz).

**Why the raw fill fails.** With commensurate periods the producer samples a fixed phase of the read sawtooth; as the clocks slip, that phase moves with beat period $N/(\varepsilon f_s)$ (50 s at $\varepsilon$ = 200 ppm). The 0.05 Hz loop treats the beat as drift.

**Timestamps.** `time.perf_counter` **[PY-PC]**, read right after the device read, is used on both sides (PortAudio's DAC time is host-API dependent **[PA-T]**). Only the phase within one period matters, so the clock offset to the device does not.

## 3. Failure Modes & Guards

| Failure | Guard |
| :--- | :--- |
| Fill and timestamp from different reads (callback preempts the producer) | Seqlock **[SEQ]**: the callback makes `read_seq` odd before trimming/reading and even after publishing $(t_r, N)$; the producer retries up to `READ_SEQ_ATTEMPTS` = 3, then uses the raw fill |
| Late or missing callback | $\varphi$ clamped to 1.5 |
| No read yet / rate 0 | Raw fill |
| Device period changes | $N$ is the latest read length |
| Allocation in the callback | Only scalar stores (`perf_counter` float, ints); no arrays |

## 4. Verified Simulation (48 kHz, 128-sample pushes in 10 ms mic bursts, 480-frame reads, 90 s, after 15 s)

Measured with the earlier target of 20 ms. The margins are not those of the app, whose target is 40 ms since; the table compares the raw fill with the estimate.

| Skew | Worst drift error raw → est | Min post-read margin raw → est | xruns |
| :---: | :---: | :---: | :---: |
| 0 ppm | 1 → 5 ppm | 15.3 → 14.0 ms | 0 |
| +50 ppm | 51 → 5 ppm | 15.3 → 14.8 ms | 0 |
| −50 ppm | 1453 → 6 ppm | 13.0 → 10.3 ms | 0 |
| +200 ppm | 1298 → 5 ppm | 5.3 → 10.3 ms | 0 |
| −200 ppm | 1306 → 6 ppm | 13.0 → 10.3 ms | 0 |
| +500 ppm | 995 → 4 ppm | 5.2 → 10.3 ms | 0 |
| −500 ppm | 990 → 7 ppm | 13.1 → 10.4 ms | 0 |

With 2 ms scheduling jitter the worst error is 21–26 ppm (raw 628–820 ppm) and the minimum margin 8.8 ms (raw 5.4 ms). With 384-sample pushes at 8 ms mic periods the error is 10–14 ppm (raw 57–71 ppm) at a ~14 ms margin. The post-read fill varies by up to one mic period because the producer's own burst phase is no longer locked by the alias; this is real buffering, not estimator error.

## 5. Mapping to Simply Voice

| Module | Class / constant | Role |
| :--- | :--- | :--- |
| `src/dsp_math/consumer_phase_fill_estimator/` | `ConsumerPhaseFillEstimator` (`MAX_PHASE` 1.5, `MID_PHASE` 0.5) | $\hat L$ |
| `src/audio/hardware_output_stream_service/` | `HardwareOutputStreamService(clock=…)`, `__m_estimate_fill`, callback seqlock | Publishes $(t_r, N)$, feeds $\hat L$ to the PI loop |
| `src/audio/master_output_constants/` | `READ_SEQ_ATTEMPTS` = 3 | Seqlock retries |
| Tests | T-CPF-01 – 03, T-HOS-13 | Estimator maths; 10 ms vs 10 ms at +200 ppm tracks within 50 ppm |
