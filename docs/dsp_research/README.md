# ResonantAudio — DSP Academic & Specialist Research Library

This folder is the **mandatory engineering reference library** for every DSP filter, conditioning stage, analyzer, and audio algorithm in **ResonantAudio**.

> **Mandatory Operating Rule (see [`AGENTS.md`](../../AGENTS.md))**:
> Every single filter in ResonantAudio **MUST** have a dedicated, source-cited research dossier in `docs/dsp_research/` backed by trustworthy peer-reviewed academic papers (IEEE, JAES/AES, Acta Acustica, EURASIP, arXiv, or standard DSP textbooks) and/or authoritative specialist documentation (ITU-T, ITU-R, EBU, WebRTC, SpeexDSP, FabFilter, Shure, DPA, iZotope). Those sources are **imperative** to how each filter's equations, detector topologies, stability guards, and scenario-specific default presets are designed and implemented.

---

## Required Structure of Every Filter Dossier

1. **Verified Bibliography (DOIs & Canonical URLs)**: Peer-reviewed papers, standards, and trusted specialist manuals.
2. **Mathematical & Algorithmic Foundations**: Exact equations, filter orders, window/frame geometry, and state machines.
3. **Failure Modes & Stability Guards**: Edge cases (crest ripple, hysteresis latch-up, double-talk divergence, stationary bias, howling, NaN/Inf).
4. **Specialist-Recommended Default Settings Matrix**: Quantitative defaults across real-world environments (quiet studio, untreated desk/PC fans, far-field mic, noisy/construction, open speakers).
5. **Direct Mapping to ResonantAudio Classes**: Exact class, constant, enum, and preset mappings in `src/dsp_nodes/`, `src/dsp_math/` and `docs/plans/`.

---

## 12-Node Filter-to-Literature Coverage Registry

| Milestone | Node ID(s) | Filter / Subsystem | Dossier File | Status | Canonical Authorities |
| :--- | :--- | :--- | :--- | :---: | :--- |
| **M09** | `input`, `output` | Mic Input DC Blocker, Trim & Output Cap | *(Inline in `DSP_SPECIFICATION.md` §11; dossier planned)* | 🟡 Baseline | Julius O. Smith III (CCRMA DC Blocker), ITU-R BS.1770-4 |
| **M09 / M11.1** | `aec` | Speaker AEC (PBFDAF/MDF), GCC-PHAT, DTD, Dereverb & Howling Guard | [`acoustic_echo_cancellation.md`](./acoustic_echo_cancellation.md) | 🟢 **Complete** | Soo & Pang (1990), Ochiai et al. (1977), Valin (2007), WebRTC AEC3, Knapp & Carter (1976), Benesty et al. (2000), Lebart et al. (2001), Habets et al. (2009), Nakatani et al. (2010), van Waterschoot & Moonen (2011), ITU-T P.340 / G.168 |
| **M11.2 (Step 1)** | `loopback` → `aec` | WASAPI Loopback Sync, DLL/PI Clock-Drift Control & Smith-Gossett ASRC | [`loopback_clock_sync.md`](./loopback_clock_sync.md) | 🟢 **Complete** | Pawig, Enzner & Vary (2010 IEEE TSP), Miyabe et al. (2015), Enzner et al. (2014), Adriaensen (2005/2012 LAC), Smith & Gossett (1984 ICASSP), Farrow (1988), Laakso et al. (1996), Microsoft WASAPI Docs, WebRTC AEC3, OBS win-wasapi |
| **M11.2 (Step 2)** | `aec` (`BulkDelayEstimator`) | Adaptive Delay Re-Unlock, DTD vs. Channel-Change Escalation & Tail-Edge Recovery | [`aec_delay_estimation.md`](./aec_delay_estimation.md) | 🟢 **Complete** | Knapp & Carter (1976), Brandstein & Silverman (1997), Chen, Benesty & Huang (2006), Bershad & Tourneret (2006), Gänsler et al. (1996), Benesty et al. (2001), Hänsler & Schmidt (2004), Ochiai et al. (1977), WebRTC AEC3 Delay Estimator, ITU-T G.168 / P.340 |
| **M11.2 (Step 3)** | `aec` (`Howl`, `PostFilter`) | DTD-Independent Emergency Howl Override & Render-Envelope RES Fallback | [`aec_howl_and_res_fallback.md`](./aec_howl_and_res_fallback.md) | 🟢 **Complete** | van Waterschoot & Moonen (2010 JAES / 2011 Proc. IEEE), Khoubrouy et al. (2015), Faller & Chen (2005), Gustafsson et al. (2002), Valin (2007), WebRTC AEC3 `ResidualEchoEstimator`, ITU-T P.340 / G.168 |
| **M11.2 (Step 4)** | `dsp_graph`, `config`, `dsp_math` | Per-Node dBFS Metering, `KD-003` Shadow Reset & Set-Based Schema V3 Migration | [`pipeline_metering_and_lifecycle.md`](./pipeline_metering_and_lifecycle.md) | 🟢 **Complete** | AES17-2020, ITU-R BS.1770-5, IEC 61606, ResonantAudio DIP Library Dependency Contract |
| **M10** | `hpf` | Butterworth High-Pass Filter | `high_pass_filter.md` *(Required before M10 Implement)* | ⚪ Pending | Butterworth (1930), RBJ Audio EQ Cookbook, Shure / DPA vocal proximity guides |
| **M11 / M11.1** | `gate` | 5-State Hysteresis Noise Gate & Adaptive Floor | [`noise_gate.md`](./noise_gate.md) | 🟢 **Complete** | Giannoulis, Massberg & Reiss (2012 JAES), Zölzer *DAFX* (2011), Reiss & McPherson (2014), Martin (2001 Minimum Statistics), Cohen & Berdugo (2002 MCRA), ITU-T P.340, FabFilter Pro-G, iZotope, Shure, *Sound On Sound* |
| **M12** | `comp`, `limiter` | Dynamic Range Compressor & Lookahead Peak Limiter | [`compressor_and_limiter.md`](./compressor_and_limiter.md) | 🟢 **Complete** | Giannoulis, Massberg & Reiss (2012/2013 JAES), McNally (1984 JAES), Abel & Berners (2003 JAES), THAT Corp (DN01A/114/115), Raffensperger (2012 DAFx), Nielsen & Lund (2000/2003 AES), ITU-R BS.1770-4/5, EBU R128 / AES TD1008, Signalsmith (2022), Zölzer *DAFX*, FabFilter Pro-C 2 / Pro-L 2, Shure / iZotope / *Sound On Sound* / Audible ACX |
| **M12 (12-002)** | `limiter` | Task 12-002 `PeakLimiterNode` Online Source Verification & Preset Benchmarks | [`limiter_node_validation.md`](./limiter_node_validation.md) | 🟢 **Complete** | Online-verified ITU-R BS.1770 / EBU R 128 (`-1 dBTP`), Nielsen & Lund AES (`0 dBFS+` / Opus), Signalsmith Audio, ACX (`-3 dB`), FabFilter Pro-L 2; all 5 presets benchmarked (`0.00 dB` overshoot) |
| **M12 (12-001)** | `comp` | Task 12-001 `CompressorNode` Numerical Validation (soft knee, upward lift, PDR correction) | [`compressor_node_validation.md`](./compressor_node_validation.md) | 🟢 **Complete** | Giannoulis, Massberg & Reiss (2012 JAES) prototyped & benchmarked at 48 kHz; corrects PDR slow-branch form and Basic-macro target |
| **M12 (12-000)** | `dsp_math`, `dsp_output_controls` | Task 12-000 Shared Dynamics Primitives & `SafetyLimiter` | [`dynamics_primitives.md`](./dynamics_primitives.md) | 🟢 **Complete** | ITU-R BS.1770-4/5 Table 3, EBU Tech 3341, Brecht De Man (2018 AES / `libebur128`), Signalsmith (2021/2022), van Herk (1992) / Gil & Werman (1993), Lemire (2006) |
| **M13** | `vad_hook` | Voice Activity Detection & Multi-Client API Hook Broadcast | [`voice_activity_hook.md`](./voice_activity_hook.md) | 🟢 **Complete** | Benyassine et al. (1997 ITU-T G.729B), Sohn, Kim & Sung (1999 IEEE SPL), Moattar & Homayounpour (2009 EUSIPCO), Martin (2001 IEEE TSAP), Ramírez et al. (2004 Speech Comm.), ITU-T P.56 / P.340, WHATWG SSE |
| **M13 (13-000)** | `speech_gate` | Neural Speech Gate research: open-source VAD survey, MarbleNet-style causal conv net, FOSS datasets, gate semantics (log: [`logs/m13_neural_vad_research_log.md`](./logs/m13_neural_vad_research_log.md)) | [`neural_vad_gate.md`](./neural_vad_gate.md) · [HTML](./neural_vad_gate.html) | 🟡 Research done · D1-D7 approved 2026-12-05 · plan v2 [`m13_neural_speech_gate_plan.md`](../plans/m13_neural_speech_gate_plan.md) in review · re-validated vs primary sources 2026-12-06 ([review](../reviews/m13_plan_validation_review.md)) | Jia et al. MarbleNet (arXiv 2010.13886), Silero VAD (MIT), Personal VAD (arXiv 1908.04284), Zazo et al. 2016, EARS / BERSt / MUSAN / LibriSpeech / FSD50K |
| **M14 / M15** | `eq`, `rta` | Multi-Band Graphic EQ & 2048-FFT Live RTA | `graphic_eq_and_rta.md` *(Required before M14 Implement)* | ⚪ Pending | RBJ Audio EQ Cookbook, ANSI S1.11 / IEC 61260, Welch (1967), Harris (1978) |
| **M16** | `denoise` | RNNoise & DeepFilterNet AI Denoiser | `ai_denoise.md` *(Required before M16 Implement)* | ⚪ Pending | Valin (2018 RNNoise, `arXiv:1709.08243`), Schröter et al. (2022 DeepFilterNet, `arXiv:2110.05588`) |
| **M17** | `anc_input`, `anc_filter` | Dual-Mic NLMS Acoustic Noise Cancellation | `dual_mic_anc.md` *(Required before M17 Implement)* | ⚪ Pending | Widrow et al. (1975, `DOI: 10.1109/PROC.1975.10036`), Haykin *Adaptive Filter Theory* |
