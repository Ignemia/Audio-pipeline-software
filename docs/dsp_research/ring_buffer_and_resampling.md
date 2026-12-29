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
| `VariableRateResampler` (clock drift) | windowed-sinc, 256 phases × 16 taps, Kaiser β 8.5, cutoff 0.90 (`ClockDriftConstants`) | design family per [RB-2],[RB-3]; exact values are project choices |
| `StreamingResampler` (rate conversion) | polyphase `firwin`, one phase per up-factor step, `max(16, ceil(32 / up))` taps per phase (half-length 16), Kaiser β 5.0, cutoff 0.96 of the lower Nyquist (`ResamplerConstants`) | design family per [RB-2],[RB-3]; exact values are project choices |
| DLL / PI loop | DLL 0.25 Hz; PI 0.25 Hz for 3 s then 0.05 Hz; max drift 0.5 % | method per [RB-4]; 0.05 Hz is the bandwidth that [RB-4] (2012, section 3.4) names for normal running, with a wider loop for the first 4 s; 0.25 Hz and 3 s are project choices |
| Browser monitor (`BrowserAudioMonitorPlayer` worklet) | target `max(768, buffer)` frames, cap `max(1536, 2 × buffer + 1024)` frames; `buffer` is the engine block size | render quantum 128 frames [RB-5] |

## 3. Notes
Python's SPSC ring relies on the GIL; an implementation without it must state the acquire/release ordering itself. Only the design families and the 0.05 Hz steady bandwidth are literature-backed; the tap, β and other bandwidth values have no external source.
