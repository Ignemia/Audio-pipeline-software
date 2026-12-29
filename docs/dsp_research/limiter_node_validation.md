# DSP Research Dossier Addendum: `PeakLimiterNode` Online Source Verification & Preset Benchmarks (`Task 12-002`)

> **Target**: `src/dsp_nodes/limiter/` (`PeakLimiterNode`, `LimiterConstants`, `LimiterPresetCatalog`, `LimiterParamKeys`, `LimiterTelemetryKeys`, `enums.py`, `__init__.py`)
> **Parent Dossier**: [`compressor_and_limiter.md`](./compressor_and_limiter.md) (§4, §7.4, §8) · **Core Engine Dossier**: [`dynamics_primitives.md`](./dynamics_primitives.md) (`SafetyLimiter` & `TruePeakOversampler`)
> **Status**: Complete — online public standards/papers verified and all 5 presets empirically benchmarked against the live `SafetyLimiter` engine at `48 kHz`.

---

## 1. Online-Verified Standards, Papers & Specialist Authorities

| # | Authority / Authors | Key Engineering Requirement Verified Online | Direct Mapping to `PeakLimiterNode` |
| :-: | :--- | :--- | :--- |
| **[LV-1]** | **ITU-R BS.1770** & **EBU R 128** | Defines minimum **4× oversampling** (`48 kHz -> 192 kHz`) for True-Peak detection and mandates **`-1.0 dBTP`** maximum broadcast ceiling. | Grounds `gamer_scream` and `broadcast_master` (`-1.0 dBTP`, `truePeak=True`) via `SafetyLimiter`'s `TruePeakOversampler`. |
| **[LV-2]** | **S. H. Nielsen & T. Lund** (TC Electronic / AES, *"0 dBFS+ Levels in Digital Mastering"*) | Demonstrated commercial masters produce `+1` to `+3 dBFS` inter-sample peaks (`0 dBFS+`) that clip consumer DACs and **lossy codecs (Opus, AAC, MP3)** via phase shift and requantization. | Grounds `opus_discord_safe` (**`-1.5 dBTP`** extra headroom for Discord/Opus MDCT transcoding) and `loud_max` (`-0.3 dBTP` instead of `0.0 dBFS`). |
| **[LV-3]** | **G. Luff / Signalsmith Audio** (*"Designing a Straightforward Limiter"*) | Combines audio lookahead delay, moving-minimum peak-hold, **pre-smooth release** (rounding turnaround corners), finite cascaded-box smoothing, and oversampled true-peak detection for zero-overshoot brickwall limiting without hard clipping. | Directly realized by `SafetyLimiter(ILevelStage)` in `src/dsp_output_controls/safety_limiter/safety_limiter.py`, wrapped cleanly by `PeakLimiterNode`. |
| **[LV-4]** | **ACX / Audible** Technical Submission Standard | Automated audiobook QC requires maximum peak **$\le -3.0\text{ dB}$**, average RMS `-23` to `-18 dB`, and noise floor $\le -60\text{ dB}$. | Grounds `headphone_safe` (**`-3.0 dBTP`** ceiling, `2.0 ms` lookahead, `1.0 ms` hold, `50 ms` release). |
| **[LV-5]** | **FabFilter Pro-L 2** Official Engineering Manual | Documents trade-off between **shorter lookahead / faster release** (live punch, low latency) vs. **longer lookahead / slower release** (clean transparency, minimal pumping), plus true-peak metering. | Grounds Basic-mode `reactionMode`: **`fast`** (`1.5 ms` lookahead / `0.5 ms` hold / `35 ms` release) vs. **`smooth`** (`3.0 ms` lookahead / `1.0 ms` hold / `75 ms` release). |

---

## 2. Empirical Preset Verification on Live `SafetyLimiter` (`48 kHz`, `128`-Sample Blocks)

Every preset in `LimiterPresetCatalog` was executed through the live `SafetyLimiter` (`src/dsp_output_controls/safety_limiter/safety_limiter.py`) and measured with an independent fresh `TruePeakOversampler` probe on:
1. `+12 dBFS` single-sample impulse (`x[200] = 4.0`)
2. `+6 dBFS` `12 kHz` $45^\circ$-phase inter-sample peak sine
3. `+18 dB` boosted `tests/samples/real_vocal_raw_48k.wav` (`3.0 s`; that recording was removed from the repository on 2026-12-21, so the "Real Vocal" figures below cannot be reproduced as measured)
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
2. **Batch-Safe `reactionMode` Mapping** *(superseded by section 5; do not implement this rule)*: Setting `reactionMode` (`"fast"` or `"smooth"`) standalone updates `lookahead`, `hold`, and `release` to the mode's calibrated defaults. Inside `apply_parameter_batch()`, explicit timing keys supplied alongside `reactionMode` (e.g., `loud_max` with `reactionMode="fast"`, `lookahead=1.0`, `release=40.0`) MUST be preserved rather than overwritten by `fast`/`smooth` defaults.
3. **Input Immutability & Non-Finite Safety**: `PeakLimiterNode._process_core()` copies & sanitizes `audio_buffer` into its pre-allocated `_out_buf` before calling `self._safety_limiter.process_inplace(self._out_buf, n)`, so the caller's input buffer is never mutated in place.
4. **Offline CLI Parity**: `src/dsp_nodes/limiter/__init__.py` exposes the guarded `NodeCliRunner.run(PeakLimiterNode, sys.argv[1:], LimiterParamKeys)` entry point.

---

## 4. Live Parameter Changes: Thread Model and Geometry Changes (Task 12-002B Part 3)

### 4.1 Sources

| ID | Source | Rule that governs the implementation |
| :--- | :--- | :--- |
| **[LV-6]** | R. Bencina, *"Real-time audio programming 101: time waits for nothing"* (`http://www.rossbencina.com/code/real-time-audio-programming-101-time-waits-for-nothing`; read through a mirror on 2026-12-03 because the host refused the connection) | Do not lock a mutex in the audio path; use *"lock-free FIFO queues to communicate commands and data between real-time and non-real-time contexts"*; prefer *"non-shared, audio-callback-only data structures"* and pre-allocate off the real-time thread. |
| **[LV-7]** | Python documentation, Library FAQ, *"What kinds of global value mutation are thread-safe?"* (`https://docs.python.org/3/faq/library.html`) | `x.field = y` and `x = y` are single atomic operations; `i = i+1` and `D[x] = D[x] + 1` are not. A single scalar or flag hand-off between threads is safe under the GIL; multi-step reconfiguration is not. |
| **[LV-8]** | Steinberg VST3 Developer Portal FAQ, *Processing* (`https://steinbergmedia.github.io/vst3_dev_portal/pages/FAQ/Processing.html`) | Parameter changes are delivered as part of the data passed to `IAudioProcessor::process`, i.e. the processor applies them on its own thread. |

### 4.2 Thread model (implemented, Part 3a)

1. **Single writer for live DSP state.** `GraphController.update_node` (including rollback), `SettingsRuntimeHydrator.hydrate_runtime`, and the `PUT /api/global` mode and device propagation no longer call `set_parameter`, `apply_parameter_batch`, `clear_parameters`, `reset`, `set_enabled`, or `set_config_mode` from HTTP threads. They submit a command to an `INodeCommandExecutor` (`src/audio/worker_command_executor/worker_command_executor.py`).
2. **No lock on the worker.** `WorkerCommandExecutor` queues commands on a `queue.SimpleQueue`; the DSP worker drains it with `get_nowait` before every block and on every idle iteration. Ownership of a command is decided by a non-blocking one-shot claim token, so a submitter that times out can cancel an unstarted command without ever blocking the worker. Submitters wait on an event with a `250 ms` timeout.
3. **Fallbacks.** With no worker attached (engine stopped or not yet started), or when called from the worker thread itself, commands run inline. On `detach_worker` the remaining queue is drained so no submitter is left waiting.
4. **Exception guard.** The worker loop wraps each block in `try/except Exception`, counts the failure (`dsp_error_count`, bounded single-line `last_error`), and continues; no logging happens in the loop.
5. **Graph, audition and calibration commands (M12 review finding 1).** `GraphController.update_edges`, `GraphController.set_audition`, `GraphController.calibrate_gate`, and `SettingsRuntimeHydrator.hydrate_runtime` (edge replacement, audition switch plus shadow-pool reset, via `_apply_audition_selection`) submit through the same executor. `AudioGraphService.replace_edges` publishes the compiled plan as one atomic reference swap under an `RLock`, but the worker takes that same lock in `get_node` during audition rendering, so an HTTP-thread recompile could stall a block; `AudioPipelineService.set_audition_selection` is a three-statement update (previous selection, active selection, crossfade trigger) that [LV-7] does not make atomic; `AuditionShadowPool.reset_all` iterates dictionaries the worker mutates while it resets stateful clones; `start_calibration` resets the gate floor tracker. Each now runs on the worker between blocks, matching the "lock-free FIFO queues to communicate commands" rule of [LV-6] and the asynchronous message-passing pattern of Dannenberg & Bencina, *"Design patterns for real-time computer music systems"* (ICMC 2005 workshop). Validation and state-store persistence stay on the HTTP thread; the loopback target sync (`_sync_aec_loopback`) opens streams and also stays off the worker.

Measured on the live HTTP stack (limiter `lookahead`/`holdMs`/`reactionMode` flips plus AEC `tailMs` flips with `preview: true` while audio flowed, about `800` PUTs per group): inline execution lost **5** (limiter) and **168** (AEC) blocks to `ValueError` in the worker; the worker executor lost **0**. Before the exception guard the same scenarios ended the worker thread entirely.

### 4.3 Geometry changes (finding recorded here; implemented in Part 3b)

`SafetyLimiter._reconfigure_windows` clears the sliding-minimum and box-smoother history on a `lookahead`/`hold`/`truePeak` change while the delay line still holds audio. Measured with a continuous `+9.5 dBFS` tone and a `-1.0 dBTP` ceiling: `lookahead 1.5 -> 3.0 ms` gave `+4.74 dBTP`, `1.5 -> 0.5 ms` gave `+6.20 dBTP`, `reactionMode fast -> smooth` gave `+4.74 dBTP`; `holdMs`, `truePeak`, `release`, and `ceiling` changes stayed at `-1.00 .. -0.99 dBTP`.

A reset without fades is not sufficient: the abrupt cut rings in the `4x` BS.1770 true-peak filter (worst of `12` change instants: `-0.85 dBTP` at `180 Hz`, `-0.40 dBTP` at `11 kHz`). A fade-in alone gave no improvement. A fade-out of at least `0.5 ms` before the reset plus a fade-in after it held every swept case (`180 Hz`, `3 kHz`, `11 kHz`; target lookahead `0.5` and `3.0 ms`) at exactly `-1.00 dBTP`. Part 3b implements this fade-out, reset, fade-in sequence inside `SafetyLimiter` on the worker thread and verifies it with an independent `4x` true-peak probe across a live geometry change.

---

## 5. `reactionMode` as a Preset: Precedence Rule (M12 review finding #8)

> Supersedes §3 rule 2 (explicit timing keys were preserved whenever present, which blocked the preset for full-state GUI echoes).

### 5.1 Defect

`apply_parameter_batch` skipped the mode's timing defaults whenever the batch contained any of `release`, `lookahead`, `holdMs`. The GUI's node PUT sends the full node state, so clicking Smooth sent `{reactionMode:'smooth', release:35, lookahead:1.5, holdMs:0.5, ...}`: only the label changed (probe: `reactionMode='smooth'`, timing `35/1.5/0.5`, latency `78` samples instead of `150`).

### 5.2 Sources

| ID | Source | Rule taken |
| :--- | :--- | :--- |
| **[LV-9]** | G. Luff / Signalsmith Audio, *"Designing a straightforward limiter"* (`https://signalsmith-audio.co.uk/writing/2022/limiter/`, read 2026-12-03) | Attack = moving-minimum + smoothing length and equals the latency; hold lengthens only the moving minimum; release is applied before the smoothing, so the three values form one coupled tuning. A mode that selects lookahead/hold/release must therefore move all three together. |
| **[LV-10]** | D. Giannoulis, M. Massberg, J. D. Reiss, *"Digital Dynamic Range Compressor Design - A Tutorial and Analysis"*, JAES 60(6), 399-408, 2012 (`https://www.aes.org/e-lib/browse.cfm?elib=16354`) | Attack/release are smoothing time constants of the gain detector and independent user controls on top of a topology; a macro that sets them is a convenience, not a separate algorithm. (Only the bibliographic record was verified online; the full text is paywalled.) |
| **[LV-11]** | FabFilter Pro-L 2 manual (see [LV-5]) | Style/lookahead/release macros are starting points the user can then override per control. |
| **[LV-12]** | IETF RFC 7396, *JSON Merge Patch* (`https://www.rfc-editor.org/rfc/rfc7396`) | Partial-update semantics: keys present in the patch are authoritative, absent keys untouched. A client that echoes the whole document sends keys that carry no intent; "preset + overrides" is not defined by the RFC, so the echo handling below is a project decision. |

### 5.3 Rule

`reactionMode` is a preset selector. Timing defaults are applied only on a mode transition, never on a re-statement of the current mode. Explicit timing keys in the same batch override the defaults unless they are a pure echo of the node's previous values.

| Case (previous mode `fast`, timing `35/1.5/0.5`) | Batch | Result |
| :--- | :--- | :--- |
| Invalid mode | `{reactionMode:'turbo', ...}` | Error `INVALID_PARAMETER`, nothing applied (no timing, ceiling, enabled, or config-mode change) |
| Mode unchanged | `{reactionMode:'fast'}` or `{reactionMode:'fast', lookahead:2.5}` | No defaults; explicit keys applied as sent; standalone `set_parameter(reactionMode, current)` is a no-op |
| Mode changes, no timing keys | `{reactionMode:'smooth'}` | Smooth defaults `75/3.0/1.0` |
| Mode changes, every present timing key equals the node's previous value (GUI full-state echo) | `{reactionMode:'smooth', release:35, lookahead:1.5, holdMs:0.5}` | Echo ignored; smooth defaults `75/3.0/1.0` |
| Mode changes, at least one timing key differs from the previous value | `{reactionMode:'smooth', release:60}` | Defaults applied first, then every explicit timing key as sent: `60/3.0/1.0` |
| Same, plus unchanged keys in the batch | `{reactionMode:'smooth', release:35, lookahead:3.0, holdMs:0.5}` | `35/3.0/0.5` (the batch is a manual timing edit; unchanged keys in it are authoritative, so persisted and cloned states round-trip) |

The result is independent of dict key order (defaults are applied before any key is forwarded). Catalog presets (`LimiterPresetCatalog`) list timing values consistent with their mode, so they apply exactly as listed in every case.

### 5.4 Rationale and known limits

- The echo test is batch-wide, not per key: a per-key test would silently replace a customised value that happens to equal the previous mode's default when a persisted `smooth` state with `release=35` is re-hydrated or cloned (`sync_from` feeds the full parameter dict into a fresh `fast` node).
- Residual ambiguity: a batch that changes mode and carries timing identical to the node's current timing is indistinguishable from an echo, so a deliberate "smooth label with exactly the previous timing" request resolves to the smooth preset. Clients wanting that state set the mode first, then the timing in a second request.
- The controller rollback calls `clear_parameters()` (node returns to `fast` defaults) before re-applying the snapshot, so it is evaluated against fast defaults under the same table.
- Implementation: `PeakLimiterNode.m_apply_parameter_batch`, `__m_is_timing_echo`, and the `REACTION_MODE` branch of `m_set_parameter`; keys in `LimiterParamKeys.TIMING_KEYS`. Tests: `tests/test_dsp/test_limiter.py` (`test_mode_change_with_full_state_echo_applies_preset`, `test_mode_change_with_explicit_changed_timing_wins_over_preset`, `test_unchanged_mode_does_not_touch_timing`, `test_invalid_mode_in_batch_rejected_without_side_effects`).
