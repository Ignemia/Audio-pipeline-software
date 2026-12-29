# Recording Analysis — 2026-12-04 09:53 UTC

**File**: `recordings/test_env/rec_20261204_095333_892_output_{raw,processed}.wav`  
**Duration**: 19.7 s | **SR**: 48 kHz | **Device**: M-Audio M-Track Solo (Line 1/2, idx 50)

> **Outcome (added later; the analysis below is the first, unconfirmed reading).** The cause was not dereverb or the compressor: PortAudio had silently negotiated a hardware rate other than the requested one, and the calibration feed outran the input ring. Fixed in `76bce75b` (`CHANGELOG.md`): a real stream-rate deviation now fails hard, the delivered block size is logged and the calibration feed is paced. The "1.5 octave shift" below does not follow from the table, where 140.5 Hz is already the second peak of the raw input. The "Likely Culprits" and "Next Steps" sections are closed; do not follow them.

## Symptoms
User reports both input and output sound "mangled" and "like an octaver deeper already on input."

## Spectral Analysis (first 2 s FFT)

| Metric | Raw Input | Processed Output |
|--------|-----------|------------------|
| Peak freq | **415 Hz** (mag 418) | **140.5 Hz** (mag 490) |
| 2nd peak | 140.5 Hz | 415 Hz |
| 3rd–5th | 131.5, 414.5, 403 Hz | 134.5, 137.5, 133 Hz |
| Energy <300 Hz | 22.3% | 21.5% |
| Energy 300–2k | 49.9% | 48.0% |
| Energy >2k | 27.8% | 30.5% |
| ZCR | ~1420 Hz | ~1483 Hz |
| Peak dBFS | -7.0 | -0.8 |
| RMS dBFS | -26.5 | -23.3 |
| Silence gap | none | 5.4% (1.07 s) |

## Interpretation
- The raw input's dominant frequency is **415 Hz** (G#4 region) — unusually high for a male voice fundamental, suggesting either a female speaker, harmonics dominance, or a hardware/driver issue.
- After processing, the strongest peak shifts down to **~140 Hz** (C#3/D3), with clustered subharmonics at 133–137 Hz. This is a **~1.5 octave downward shift**, matching the user's "octaver deeper" report.
- The ZCR *increases* from 1420 → 1483 Hz despite the spectral center moving down, indicating added high-frequency noise/artifacts (likely from clipping, aliasing, or heavy compression).
- The processed file has a **1.07-second silence gap** (5.4% of duration), suggesting a buffer underrun or engine stall during recording.

## Likely Culprits (from node_params_snapshot)
1. **AEC Dereverb** (`dereverbEnabled: true`, `dereverbStrength: 100%`, `roomRt60Ms: 450`) — aggressive dereverb on a small room creates comb filtering that cancels midrange and reinforces subharmonics.
2. **AEC Strength** (`aecStrength: 100%`, `gainFloorDb: -24 dB`) — maximum suppression may be over-attenuating the direct signal, leaving only residual low-frequency leakage.
3. **Compressor** (`thresh: -24 dB`, `ratio: 4:1`, `makeup: 5.5 dB`, `whisperBoost: 7.5 dB`) — heavy gain makeup on a compressed signal can amplify low-frequency artifacts.
4. **Gate sidechain** (`sidechainHpfHz: 250`, `sidechainLpfHz: 4500`) — bandpass-limited detection may cause pumping that modulates the full-band signal.

## Next Steps (afternoon investigation)
1. **Disable AEC dereverb** (`dereverbEnabled: false`) and re-record to isolate whether comb filtering causes the octave shift.
2. **Reduce AEC strength** to 50% and raise `gainFloorDb` to -12 dB.
3. **Check hardware sample rate**: verify the M-Audio device is actually running at 48 kHz (not 96 kHz captured as 48 kHz, which would cause a true -1 octave shift).
4. **Inspect resampler**: confirm `StreamingResampler` identity mode when src_rate == dst_rate; check for latency-induced phase issues.
5. **Test with gate/compressor bypassed** to determine if dynamics processing contributes to the artifact.

---
*Analysis performed 2026-12-04 via WSL Ubuntu 24.04 with numpy 2.5.5 FFT.*