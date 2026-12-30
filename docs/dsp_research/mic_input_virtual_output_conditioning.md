# DSP Research Dossier: Mic Input & Virtual Output Conditioning (DC Blocker, Gain Smoothing, Output Cap) — Milestone 09

> **Target classes**: `DcBlockerFilter` (`src/dsp_math/dc_blocker_filter/`), `ParameterSmoother` / `OnePoleSmoother` (`src/dsp_math/`), `MicInputNode` (`src/dsp_nodes/mic_input/mic_input_node/`), `VirtualOutputNode` (`src/dsp_nodes/virtual_output/virtual_output_node/`), constants `DspPrimitiveConstants`.
> **Status**: Baseline complete (rev. 1, 2026-12-09). Full working dossier: `agent_memory/artifacts/dossiers/m09_io_aec/` (local, untracked).

---

## 1. Verified Bibliography

| # | Source | Canonical URL | Used for |
| :- | :--- | :--- | :--- |
| **[IO-1]** | J. O. Smith III, *Introduction to Digital Filters*, "DC Blocker" (CCRMA) | https://ccrma.stanford.edu/~jos/fp/DC_Blocker.html | first-order DC blocker: zero at DC, pole at z = R just inside the unit circle |
| **[IO-2]** | R. Lyons, "Linear-phase DC Removal Filter" (DSPRelated) | https://www.dsprelated.com/showarticle/58.php | related alternative (linear-phase); the IEEE paper Yates & Lyons, "DC Blocker Algorithms", *IEEE Signal Processing Magazine* 2008 (DOI 10.1109/MSP.2007.914713) is paywalled and **not** verified against full text |
| **[IO-3]** | ITU-R BS.1770-5 and EBU R 128 (2023) | https://www.itu.int/rec/R-REC-BS.1770 , https://tech.ebu.ch/docs/r/r128.pdf | −1 dBTP true-peak ceiling context for the output cap |

## 2. Design (as built)

| Stage | Value in code | Basis |
| :--- | :--- | :--- |
| DC blocker | 1st-order, 5 Hz (`DC_BLOCK_DEFAULT_HZ = 5.0`), float64 state | [IO-1]. Pole radius R ≈ 1 − 2π·fc/fs ≈ 0.99935 at 48 kHz (derived approximation, not quoted from the source) |
| Gain/trim smoothing | soft-start glide (`SoftStartGlide`: four one-pole smoothers in a row, each 4.352 times faster, so a step reaches 63 % after the smoothing time but starts without a kink), default 5 ms, range 0-30 ms (`IoNodeConstants`, `DEFAULT_SMOOTH_MS = 5.0`) | design choice against zipper noise; no standard prescribes it |
| Output cap | `outputCap` safety ceiling in `VirtualOutputNode` | design choice; see [IO-3] for the −1 dBTP convention |

## 3. Failure modes & guards
- DC offset accumulates in downstream dynamics detectors → blocker sits first in the chain.
- Zipper noise on gain steps → soft-start glide with 0-30 ms range; 0 ms = immediate.
- Cap clipping: telemetry exposes Clip/Cap counters; the cap is a safety net, not a limiter (M12 handles dynamics).

## 4. Limitations
Only [IO-1] was verified at source text level; [IO-2]'s IEEE counterpart and AES17 are paywalled. Values for smoothing and cap are engineering defaults.
