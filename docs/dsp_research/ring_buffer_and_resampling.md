# DSP Research Dossier: SPSC Ring Buffer, Resampling & Clock-Drift Control — Milestone 06

> **Target classes**: `SpscRingBuffer` (`src/dsp_math/spsc_ring_buffer/`), `StreamingResampler` / `VariableRateResampler` / `AudioFormatAdapter` (`src/dsp_math/`), `ClockDriftController`, `PacketTimingDll` (`src/dsp_math/`), `FillLevelDriftController`, browser `BrowserAudioMonitorPlayer` (`frontend/webapp/src`).
> **Status**: Baseline complete (rev. 1, 2026-12-09). Working dossier: `agent_memory/artifacts/dossiers/m06_ring_buffer_resampling/` (local, untracked). Drift-control theory also in [`loopback_clock_sync.md`](./loopback_clock_sync.md).

## 1. Verified Bibliography
| # | Source | URL / DOI | Used for |
| :- | :--- | :--- | :--- |
| **[RB-1]** | R. Bencina, "Real-time audio programming 101: time waits for nothing" (2011) | http://www.rossbencina.com/code/real-time-audio-programming-101-time-waits-for-nothing | no locks, no allocation in audio callbacks |
| **[RB-2]** | J. O. Smith III, "Digital Audio Resampling Home Page" (CCRMA) | https://ccrma.stanford.edu/~jos/resample/ | bandlimited interpolation |
| **[RB-3]** | SciPy, `resample_poly` | https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.resample_poly.html | polyphase resampling |
| **[RB-4]** | F. Adriaensen, "Using a DLL to filter time" (LAC 2005); "Controlling adaptive resampling" (LAC 2012) | https://kokkinizita.linuxaudio.org/papers/usingdll.pdf ; https://kokkinizita.linuxaudio.org/papers/adapt-resamp.pdf (LAC proceedings) | DLL / adaptive-resampling control loop |
| **[RB-5]** | W3C, Web Audio API 1.1 (AudioWorklet, render quantum) | https://www.w3.org/TR/webaudio/ | 128-frame render quantum |
| **[RB-6]** | L. Lamport, "Specifying concurrent program modules", TOPLAS 5(2), 1983 | https://doi.org/10.1145/69624.357207 | SPSC correctness argument (DOI not re-verified this audit; paywalled) |

## 2. As-built values vs literature
| Item | Code | Literature |
| :--- | :--- | :--- |
| Resampler | polyphase windowed-sinc, 256 phases × 16 taps, Kaiser β 8.5, cutoff 0.90 | design family per [RB-2],[RB-3]; exact values are project choices |
| DLL / PI loop | DLL 0.25 Hz; PI 0.25 Hz for 3 s then 0.05 Hz; max drift 0.5 % | method per [RB-4]; bandwidths are project-tuned |
| Browser monitor | worklet target 768 / cap 1536 frames @ 48 kHz | render quantum 128 frames [RB-5] |

## 3. Notes
Python's SPSC ring relies on the GIL; the Rust port must restate acquire/release ordering (see RUST_MIGRATION_GUIDE). Only design families are literature-backed; numeric tap/β/bandwidth values have no external source.
