# Simply Voice — Known Defects & Deferred Improvements

This document tracks verified real-world defects, acoustic corner cases, and deferred quality-of-life improvements discovered during live hardware and integration testing. Each entry records reproduction conditions, engineering root-cause hypotheses, workarounds, and planned resolution milestones.

The ResonantVAD detector and `tools/vad_training/` were removed on 2026-12-29. Resolved entries that name them are
kept as history; there is nothing left to check for them.

---

## Open and Deferred Defects

| Defect | Severity | Status | Problem |
| :--- | :--- | :--- | :--- |
| `KD-068` | Critical | Mitigated | A Preempted Web or Telemetry Thread Stops All Audio Threads for up to 100 ms (Interpreter Lock) |
| `KD-069` | Critical | In Progress | The Echo Canceller Makes Steps Every 2.7 ms While the Headset Plays Sound |
| `KD-072` | High | Mitigated | A Late Microphone Callback or a Full Input Buffer Cuts Samples Out of the Voice |
| `KD-073` | High | In Progress | A Late Denoise Block Lets the Raw Microphone Through for About 21 ms |
| `KD-074` | High | In Progress | The Output Skips Queued Sound Without a Blend After a Stall |
| `KD-076` | High | Open | The Compressor Raises the Voice After the Limiter, and the Output Cuts the Peaks Off |
| `KD-078` | Medium | Open | Key and Mouse Clicks Pass While the Speech Gate Is Open |
| `KD-079` | Critical | Open | Audio, API and Web Page Are Not Independent Layers |
| `KD-080` | Low | Open | The Start and Setup Scripts Are Written Twice and Drift Apart |
| `KD-008` | Low | Deferred | Low-Rate (8/16 kHz) Microphones: Output Sink Start-Up Excursion and Extra Latency With Long Blocks |
| `KD-009` | Low | Deferred | Output Sink Start-Up and Stall Transients (Drift Excursion, Slow Settling, ~15 ms Stall Tolerance) |
| `KD-061` | Medium | Open | Echo Canceller Resets Itself on the New Test Speech in the Closed-Loop Test |
| `KD-063` | Very Low | Deferred | Room Noise Gets Past Inworld Behind the Gates |
| `KD-064` | Low | Deferred | Inworld Answers Late a Few Times After It Starts |
| `KD-067` | High | Open | The Total Delay Is Too Long, Mostly Because Silero Needs a Long Lookahead |

---

## 🎯 Open-Speaker Echo Handling Progress Tracker (`MicInputNode` Gain Ladder)

Because live speaker-to-mic loop stability improves monotonically as we fix clock drift, delay lockup, howling protection, and residual suppression, progress on `KD-001` and `KD-002` is benchmarked against the **maximum `Mic Input` gain (`trim`)** at which open-speaker monitoring handles echo cleanly without feedback runaway:

| Input Gain (`trim`) | Status | Milestone / Date | Live Verification Summary |
| :---: | :--- | :--- | :--- |
| **`-8.0 dB`** | ✅ Baseline | **M09** (2026-11-29) | Initial pre-gate/pre-ASRC ceiling before ambient self-oscillation on open speakers (`KD-001`) |
| **`-6.0 dB`** | ✅ **Achieved** | **M11.2 Step 1 (`34eaa223`)** (2026-12-02) | Verified live after event-driven WASAPI loopback + Silent Render Keeper + Adriaensen DLL/PI + Smith-Gossett ASRC (`+2.0 dB` live stability headroom over M09 baseline) |
| **`0.0 dB`** | 🧪 **Impl. · Pending Live Check** | **M11.2 Steps 2–4** (2026-12-02) | `DelayLockSupervisor` adaptive re-unlock + 5-criteria emergency howl override + WebRTC `NonLinearEstimate` RES fallback implemented & automated-verified; ready for live speaker check |
| **`+10.0 dB`** | 🚀 **Stretch Target** | **Future High-Gain Hardening** | Target stable open-speaker echo cancellation even at `+10.0 dB` boosted mic trim |

---

## Active Defects

### `KD-079` — Audio, API and Web Page Are Not Independent Layers

- **Status**: `Open` (2026-12-29)
- **Severity**: `Critical` (architecture; milestone of its own, priority 10 of 10; root of `KD-068`)
- **Component**: process structure (`main.py`, `src/app/`), `src/api/`, `src/audio/`, `src/dsp_graph/`, `src/config/`, `frontend/webapp/`
- **Reported During**: maintainer's requirement, 2026-12-29

#### Required Architecture
1. **Backend.** Everything that relates to audio. A standalone program that runs without any API or frontend, and the process with the highest priority of the whole application.
2. **API.** Connected to the backend's configuration and application settings and to nothing else; a change through this layer changes only those. Two of them:
   - a local API with a message interface, for frontends that do not run in a browser;
   - a web API with FastAPI, for the web page.
3. **Frontend.** A separate small application that only lets the user send API requests. Today the web page; later also a Dear PyGui frontend and that of the separate Rust version.

The one exception for sound: if no hardware device is chosen for the monitor, the frontend may play it (today in the browser window). With a device chosen, the backend plays the monitor there directly and nothing goes through a frontend.

#### Observed Behavior
- Backend, API and page server are threads of one Python process, so they share one interpreter lock and one priority. A web or telemetry thread can stop all sound (`KD-068`).
- `src/api` imports audio and graph code directly: `src/audio` in 12 files, `src/dsp_graph` in 13, `src/dsp_nodes` in 4, `src/visualizer` in 5.
- API requests act on live audio objects (start and stop of the engine, Solo, recording, calibration), not only on settings.
- The other direction is clean: no file in `src/audio`, `src/dsp_graph`, `src/dsp_nodes` or `src/config` imports `src/api`.

#### Technical Root Cause
- The proof of concept grew from one HTTP server around the engine. There is no contract between the layers that could cross a process border: controllers hold references to engine and graph objects.

#### Decided by the Maintainer (2026-12-29)
- **Actions** (record, Solo, calibrate, refresh devices, restart) are trigger signals: an API call that the backend handles and answers with its status when it is done.
- **Rolling actions** (such as recording): the answer says that the action has started and names the address of a WebSocket. The frontend connects there and follows the progress. The socket exists only as long as the action, and only for actions that need one.
- **Meters, spectrum, status** go to the frontend over a WebSocket of the web API (FastAPI). The backend's audio side writes them into **shared memory**, and the API process reads and broadcasts them, only while somebody needs them. No broadcast thread in the backend: it would share the interpreter lock with the audio threads (`KD-068`).
- **Monitor sound without a chosen device** goes over a socket. Preferred: a broadcast directly from the backend (less delay, deeper integration); the alternative is through the API.

#### Questions the Plan Must Answer
- Layout of the shared memory: who creates and removes it, how a reader notices a stopped backend, and how it never sees a half-written block. The audio side must not wait or allocate for it.
- A browser can open only a WebSocket, not a plain socket. Who serves the direct monitor broadcast, and how are foreign web pages kept out of it?
- An action must not depend on its socket: a closed page may not end a recording, and a page that opens later must find the running action.
- Who owns the settings file, and what happens when the API or a frontend starts, stops or crashes while sound is running?
- Which layer do the tray, hotkeys and the game warning belong to?

#### Workaround
- None for the structure. For the sound: see `KD-068`.

#### Planned Resolution Path
- Research and plan in review round 7, together with FastAPI and Pydantic; then a milestone of its own with the maintainer's approval. No part of it in the running fix rounds.
- Until then no new code in `src/api` may reach into `src/audio`, `src/dsp_graph` or `src/dsp_nodes`.

---

### `KD-080` — The Start and Setup Scripts Are Written Twice and Drift Apart

- **Status**: `Open` (2026-12-29)
- **Severity**: `Low` (maintenance; every script fix is needed twice)
- **Component**: `run.ps1`, `run.sh`, `setup.ps1`, `setup.sh`, `requirements_hash.ps1`, `requirements_hash.sh`, `setup_parts/`
- **Reported During**: full-tree review round 1 (`REUSE-BUILD-02`), 2026-12-29

#### Observed Behavior
The same program exists in PowerShell and in shell: arguments, saved flags, finding and ending the server, waiting, status, logs and the requirements record. Where they differ today:
- **Ending the server**: `run.sh` sends SIGINT, SIGTERM and SIGKILL with 10 s each (up to 30 s, the first is a clean shutdown); `run.ps1` kills at once (`taskkill /F`) and waits 10 s.
- **Saved flags**: `run.ps1` keeps them in `.run/server.json`, `run.sh` in `.run/server.pid` and `.run/server.args`.
- **Commands**: `install-inworld`, `remove-inworld`, `install-npu` and `remove-npu` are commands of `run.ps1` only; `run.sh` refuses them and names the Python tool for Inworld (NPU is Windows only).

The other differences the review named are repaired: flags after `stop`, one log file, refusal of mistyped words, and one requirements record per language.

#### Technical Root Cause
The logic lives in the scripts, and each system needs its own script language.

#### Workaround
Change both scripts together. `tests/test_tools/test_run_script.py` runs only the script of the current system.

#### Planned Resolution Path
- Handled in review round 7 (maintainer, 2026-12-29).
- Proposed: the scripts only find or create `.venv` and call one tested Python tool (`tools/server_runner/`), which starts the server with a list of arguments. New classes, so it needs a plan and the maintainer's approval.

---

### Highest Priority: Clicking Bursts Heard on Calls (`KD-068` – `KD-078`, logged 2026-12-28)

A listener on a call hears "random bursts of clicking sounds" from the app's virtual cable. The entries below, together with the solved ones of this range under Resolved Defects, are all the mechanisms found in the code that can produce a click, gap or jump on that setup (WASAPI shared mode, buffer `1024`, VB-Cable, headset loopback as echo reference, a game running). They come before everything else, in this order. Which of them the listener heard is not proven yet.

"Measured" means that the real engine, chain and output code ran against simulated devices, or the real chain ran offline on `tests/samples`; no real device was used. "Bench" is a run of 45 or 60 s at buffer `1024`. "Full load" means that busy threads fill all processors the test may use.

---

### `KD-068` — A Preempted Web or Telemetry Thread Stops All Audio Threads for up to 100 ms (Interpreter Lock)

- **Status**: `Mitigated` (2026-12-29: the app runs at high priority; automated tests, not yet heard beside a game). The full cure is `KD-079`
- **Severity**: `Critical` (likely cause of the reported clicks; several bursts per minute under full load)
- **Component**: process start (`src/app/application_launcher/`), `src/win32/`, every Python thread without a raised priority: `src/api/http_control_server_service/http_control_server_service.py` (the server thread), `src/api/telemetry_stream_service/`, `src/api/spectrum_stream_service/`
- **Reported During**: call with a listener; diagnosis 2026-12-28

#### Observed Behavior
- Heard: a burst of short gaps and clicks at random moments, while a game loads the processor and the web page is open.
- Trigger: all processors busy (six busy threads on nine processors were enough for a few), page open on Stats or the canvas.
- Measured, bench with the page open and full load, six runs: `25` – `230` holes of 10 ms in the device stream per minute and both sound callbacks `35` – `105 ms` late at worst (once `170 ms`). Same load without the page: `0` holes (one run). Same load, but the busy threads at a lower priority than the app: `0` holes (two runs).

#### Technical Root Cause
- The microphone, output, DSP and denoise threads run in Windows' "Pro Audio" class (`AudioThreadPriority`, `src/win32/audio_thread_priority/`), but every one of them needs Python's interpreter lock. The web server and the two 30 Hz page streams run at normal priority. When Windows takes the processor from such a thread while it holds the lock, all audio threads wait until it runs again. Windows does not lend priority through this lock. A foreground program's time slice is about 94 ms, which fits the measured stalls.
- The build before `a9fd094d` was worse: the DSP thread itself ran at normal priority (`28` – `242` empty rings per minute under the same load).

#### Workaround
- If clicks are still heard: close the web page during calls.

#### Done
- The whole process runs in Windows' high priority class, never realtime (approved by the maintainer, 2026-12-29): `RealTimePreparer` and `ProcessPriority` (`src/app`), `ProcessPriorityClass` (`src/win32`). Elsewhere it asks for a nice value of `-10`, which few accounts may set. When the system refuses, the app runs on at normal priority and its log says so once, also without `--dev`.
- It rises only from normal. A priority chosen by whoever started the app stays, so a test copy started low stays behind a game, and no automated test can raise its own process (`Keep_Test_Priority` in `tests/conftest.py`).
- Tests: `tests/test_app/test_process_priority.py`, `tests/test_app/test_real_time_preparer.py`. The bench above, where the load ran below the app's priority, showed `0` holes; it was not repeated.

#### What Remains
- The web, telemetry and sound threads still share one interpreter lock. Python work of the app itself can still hold up the sound for a few milliseconds, and another program at high priority can stop it as before.
- The app's web work now goes before the game too.
- Inworld runs in a process of its own, which stays at normal priority: under full load its blocks can still come late (`KD-073`).
- Without the right to raise the priority (most Linux and macOS accounts, Docker) nothing has changed.
- The cure is a separate process for the sound (`KD-079`), or sound callbacks in C (the separate Rust version).

---

### `KD-069` — The Echo Canceller Makes Steps Every 2.7 ms While the Headset Plays Sound

- **Status**: `In Progress` (2026-12-28; the steps are blended away since 2026-12-29, see "Left to do")
- **Severity**: `Critical` (needs no load; the most frequent click source measured, also without any echo)
- **Component**: `src/dsp_nodes/aec/pbfdaf_echo_canceller/pbfdaf_echo_canceller.py` (`__m_promote_shadow`, `__m_guard_foreground`), `src/dsp_nodes/aec/pbfdaf_echo_canceller/dsp.py` (`Aec_Project_Non_Amplifying`)
- **Reported During**: sweep for `KD-068`, 2026-12-28

#### Observed Behavior
- Heard: fine clicks and crackle on the own voice, only while the loopback device plays something (the other person's voice, game sound).
- Trigger: speak while the headset plays. A headset without any echo is enough.
- Measured offline with the user's settings, 20 s of speech each: the canceller turns `4` – `6` click-like events of its input into `26` – `82`, about 95 % of them exactly on a 128-sample edge. After the whole chain `6` – `34` remain (`2` – `6` with the canceller off). Without AI Denoise: `26` – `86` instead of `3` – `8`. Same result on `ff49f735`.

#### Technical Root Cause
- The echo estimate changes abruptly from one 128-sample block to the next, without a transition. The learned filter is copied over the used one, a diverged filter is cut to a quarter, and `Aec_Project_Non_Amplifying` scales the estimate anew in a third to a half of all blocks. The last one causes about 80 % of the steps above `-50 dBFS`.
- With a headset there is nothing to learn, so the filter never settles and this goes on all the time. A delay jump (`EchoHopProcessor`, the adaptive filter then starts over) or a missing reference block after a stall (`KD-068`) starts it again.

#### Workaround
- With a headset, set the echo canceller to "OFF — Headphones Only".

#### Planned Resolution Path
- Done on 2026-12-29, see "Fixed". Left: "Left to do".

#### Fixed (2026-12-29)
- Each block goes over from the filter and scale of the previous block to the new ones with a raised cosine (`Aec_Subtract_Blended`), as SpeexDSP does ("Apply a smooth transition so as to not introduce blocking artifacts", `mdf.c`). A silent microphone switches at once. The better filter is taken over before it learns from the same block, so both ends of the blend are estimates that exist anyway: no additional FFT, about `4` µs more per 2.7 ms block (`246` to `250` µs).
- Measured with the user's settings on eight cases of 20 s (two speakers; voice or game sound in the headset; no echo or a weak one): the input has `7` – `9` click-like events, the canceller's output had `56` – `190` and has `8` – `10` now. Whole chain, two cases: `10` and `7` before, `3` and `3` now, `2` and `6` with the canceller off; without AI Denoise `23` and `103` before, `3` and `3` now, `4` and `8` with the canceller off.
- Echo reduction on a real echo path, mean of six cases: `45.6` dB before, `45.4` dB now (worst case `0.4` dB less). While both speak: `0.8` and `0.9` dB. The voice level changes by at most `0.07` dB.
- New golden vector `out__node_aec` only (approved by the maintainer on 2026-12-29, for this change only): largest difference `0.019`, `-54` dBFS on average. All other arrays are the same bit for bit.
- Test: `tests/test_dsp/test_aec_block_edges.py`.

#### Left to do
- Pause the canceller while it finds no echo: it still works on the voice, only without steps.
- A delay jump (`EchoHopProcessor.__m_align_reference`) or a missing reference block after a stall (`KD-068`) still changes the estimate at once.
- A listening test on a call.

---

### `KD-072` — A Late Microphone Callback or a Full Input Buffer Cuts Samples Out of the Voice

- **Status**: `Mitigated` (2026-12-29, automated tests and a simulation; not measured with a real microphone)
- **Severity**: `High`
- **Component**: `src/audio/microphone_link/microphone_link.py` (`__m_on_input_callback`), `src/dsp_math/spsc_ring_buffer/spsc_ring_buffer.py` (`m_write`)
- **Reported During**: diagnosis of `KD-068`, 2026-12-28

#### Observed Behavior
- Heard: a single click and a tiny jump forward in a word; many in a row under load.
- Trigger: the microphone callback more than about 20 ms late, or the DSP thread stalled for longer than four blocks.
- Measured in the bench under load: up to about `100` microphone callbacks per minute late enough to lose samples. It is reasoned from PortAudio's code that Windows drops them; the bench has no real capture buffer.

#### Technical Root Cause
- Windows overwrites unread capture packets and PortAudio joins the rest without a word: it never sets `input_overflow` for WASAPI, so the loss was not counted either.
- When the input ring is full, `m_write` drops the newest samples. The overrun counter moved, but the two ends were joined without a fade.

#### Done (2026-12-29)
- A WASAPI microphone gets a buffer of one block and the longer of a block and 40 ms (`CAPTURE_RESERVE_MS`), at buffer `1024` 61 ms instead of 43, at `256` 45 ms instead of 15. The input ring takes all of it at once. PortAudio empties the buffer every few milliseconds, so it delays nothing; other sound systems fill it first and keep their own size.
- Simulated (all threads stop, real output code, buffer `1024`, with the longer output of `KD-070` and `KD-071`): 45 ms cost `10` ms of the voice before and `0` now, 60 ms `23` and `3`. At buffer `256`, 30 ms cost `23` ms before and `0` now.
- 40 ms is about as long as the output lasts, on purpose. A larger reserve saves only sound for which the output has already played silence: it then arrives late, up to 70 – 100 ms for more than ten seconds with a reserve of 100 ms. With 40 ms the voice is at most about 20 ms later than before for a few seconds after a stall that has emptied the output, never without one.
- A callback that comes later than the WASAPI buffer lasts counts as one loss (`microphone_losses`, "Lost at microphone" on the page). It can count up to one block too early, and one loss says nothing about its length.
- When the input ring was full or a callback failed, the next sound starts at the last sample that was kept and moves to its own level within 5 ms (`CAPTURE_JOIN_MS`), so there is no step.
- Tests: `tests/test_audio/test_microphone_link.py`, `tests/test_audio/test_sound_device_stream_factory.py`.

#### What Remains
- A stall of more than about 50 ms still loses sound inside Windows. It is counted, but its edge is hard, because PortAudio does not say where it is. The output has run dry by then as well.
- A larger reserve needs more delay after a stall, or an output that drops what is too late (`KD-074`).

---

### `KD-073` — A Late Denoise Block Lets the Raw Microphone Through for About 21 ms

- **Status**: `In Progress` (2026-12-28; the three fixes below are in since 2026-12-29, see "Left to do")
- **Severity**: `High`
- **Component**: `src/dsp_nodes/denoise/denoise_inference_worker/denoise_inference_worker.py` (`m_pull`), `src/dsp_math/dry_wet_mixer/dry_wet_mixer.py` (`m_mix_into`), `src/dsp_nodes/denoise/denoise_constants/denoise_constants.py` (`DEFAULT_STABILITY_MS`, `SPEED_LIMIT_P95_MS`)
- **Reported During**: denoise fixes, 2026-12-28

#### Observed Behavior
- Heard: a short burst of room noise, breath or keyboard between words. It fades in and out, so it is a puff more than a click.
- Trigger: load, or a model close to the speed limit, with "Extra stability buffer" at 0 ms.
- Measured offline: each late block is more than 15 dB louder than the clean output for about 19 ms. Bench: `0` – `1` of 2800 blocks without load, up to `77` per minute under load, and `46` in 45 s with a 20 ms Python job every 200 ms on an otherwise idle machine.

#### Technical Root Cause
- The delay is one hop plus one block, with no reserve at an "Extra stability buffer" of 0 ms, the default until 2026-12-29. The policy "dry" then mixes in the untouched microphone at full level, although the model had just reduced it by up to 60 dB.
- `SPEED_LIMIT_P95_MS = 10` alone accepted models that need 30 ms for the three hops which can fall into one block of 21 ms.

#### Workaround
- Set "Extra stability buffer" to 20 ms, or "When the PC can't keep up" to "Mute".

#### Planned Resolution Path
- Done, see "Fixed". Left: "Left to do".

#### Fixed (2026-12-29)
- The policy "dry" plays the microphone at the level that the output had last, for up to 100 ms, and then rises to the full level within 100 ms (`DryWetMixer`). No delay. Measured on two noisy sample voices with DPDFNet-8, 288 single late blocks of 1024 samples: pieces of 5 ms more than 15 dB louder than the clean output `47` % before, `9` % now; the middle late block in a pause has `-78` dBFS instead of `-25`. What is left are blocks at the end of a word. The price: a word that starts in a late block begins up to 21 ms later (`14` % of the pieces are more than 6 dB too quiet). Cost: about `2` µs per block of 21 ms, `13` µs for a late one.
- "Extra stability buffer" is 20 ms by default (approved by the maintainer on 2026-12-29); it costs 20 ms of delay and can be lowered in the dialog (Advanced, Performance). New setups, a reset to the defaults and settings files from before the buffer existed (schema 4 and older) get it.
- The speed check at the start counts the hops of one block together (`DenoiseSpeedBudget`): at 1024 samples three hops have to fit into 21.3 ms plus the stability buffer. Without a buffer that is `7.1` ms per hop instead of `10`, with 20 ms it stays `10`. A model that is too slow gives way to the next one, as before.

#### Left to do
- Setups that are saved with 0 ms keep it: the file does not say whether somebody chose the 0 or never touched it. There the buffer has to be raised by hand.
- The speed is checked when the model is loaded. A larger device buffer or a smaller stability buffer chosen later is not checked again before the next start of the app.

---

### `KD-074` — The Output Skips Queued Sound Without a Blend After a Stall

- **Status**: `In Progress` (2026-12-28; the output is fixed since 2026-12-29, the echo reference is left)
- **Severity**: `High`
- **Component**: `src/audio/drift_corrected_output_feed/drift_corrected_output_feed.py` (`m_audio_callback`), fixed; the same for the echo reference in `src/audio/loopback_clock_synchronizer/loopback_clock_synchronizer.py`
- **Reported During**: diagnosis of `KD-068`, 2026-12-28

#### Observed Behavior
- Heard: one sharp click and a missing piece of a word, shortly after a gap.
- Trigger: a stall of the output callback while the DSP thread catches up.
- Measured in the bench: up to `10` skips in 45 s in the new build under load, up to `33` per minute in the old one, `0` without load. It is counted as `hard_skips`.

#### Technical Root Cause
- When the ring is over-filled, `m_skip` moves the read position in one step. The samples before and after do not fit together. The skip when the sound starts again after a hole does the same, but from silence (`KD-070`).
- In the echo reference such a skip moves the reference and restarts the steps of `KD-069`.

#### Workaround
- None. The measures of `KD-068` prevent most of it.

#### Planned Resolution Path
- For the echo reference: decide it together with what is left of `KD-069`. Nobody hears the reference, so a blend there only helps if the canceller takes the jump better with it.

#### Fixed (2026-12-29)
- The output blends over 5 ms from the first skipped samples into the sound at the new read position (`OutputCutFader.m_skip`), and the sound that starts again after a hole fades in. No delay. A skip during a running blend waits for its end. Measured as in `KD-070`: the largest step was `0.93` and is `0.030` now. Test: `tests/test_audio/test_output_cuts.py`.

---

### `KD-076` — The Compressor Raises the Voice After the Limiter, and the Output Cuts the Peaks Off

- **Status**: `Open` (2026-12-28)
- **Severity**: `High` (only on loud speech)
- **Component**: default order of `limiter` (7) and `comp` (8) in `src/dsp_nodes/default_node_catalog/default_node_catalog.py`, `src/dsp_output_controls/ceiling_cap/ceiling_cap.py` (`m_process_inplace`), `src/dsp_nodes/compressor/compressor_engine/compressor_engine.py` (`__m_apply_gain`)
- **Reported During**: sweep for `KD-068`, 2026-12-28

#### Observed Behavior
- Heard: crackle on loud syllables, laughing or shouting.
- Trigger: a loud voice with compressor makeup (here 5.7 dB plus whisper boost 5.5 dB).
- Measured offline, 20 s of speech: microphone peaks at `-1 dBFS` reach `+3.8 dBFS` after the compressor, and `318` samples in `77` places are cut flat at the `-2 dB` cap. At `-8 dBFS`: `0` – `23` samples in up to `6` places.

#### Technical Root Cause
- The limiter stands before the compressor, so nothing smooth catches the makeup gain. The last stage is `np.clip`.

#### Workaround
- Put the limiter after the compressor in the node graph, or lower the makeup.

#### Planned Resolution Path
- **Investigate first, change nothing yet** (maintainer, 2026-12-29). Review round 7 compares the two options and recommends one:
  - the limiter after the compressor in the default chain: changes a decided order, the golden vectors and the sound of existing setups;
  - an output cap that lowers the level smoothly instead of clipping: works for every chain, but needs lookahead or a soft curve.
- To answer: how each sounds on loud speech, laughing and shouting, what each costs in delay, what happens to saved chains, and how often the clipping happens with the maintainer's own settings.

---

### `KD-078` — Key and Mouse Clicks Pass While the Speech Gate Is Open

- **Status**: `Open` (2026-12-28)
- **Severity**: `Medium` (real clicks from the room, no fault in the sound path; still a likely explanation while gaming)
- **Component**: `src/dsp_nodes/speech_gate/`, `src/dsp_nodes/denoise/`, `src/dsp_nodes/compressor/`
- **Reported During**: sweep for `KD-068`, 2026-12-28

#### Observed Behavior
- Heard: bursts of clicks while the person speaks, never in silence.
- Trigger: typing or mouse clicks during speech.
- Measured offline with artificial key clicks of `-30 dBFS`: nothing in a silent room, but about `-31 dBFS` at the output while speaking (`-21 dBFS` without AI Denoise); `51` of `55` keys stay above `-45 dBFS`.

#### Technical Root Cause
- The speech gate opens for the voice and lets everything else through with it. The denoise model leaves part of short clicks near speech, and the compressor raises it.

#### Workaround
- Move the microphone away from the keyboard, or lower the compressor's makeup and whisper boost.

#### Planned Resolution Path
- Confirm on the real voice first (type without and while speaking). Then a transient suppressor for short broadband clicks: new node work, needs research and a plan.

---

### `KD-008` — Low-Rate (8/16 kHz) Microphones: Output Sink Start-Up Excursion and Extra Latency With Long Blocks

- **Status**: `Deferred` until Phase 5 is complete (user, 2026-12-09). Mitigated 2026-12-09: the chunked push removed the constant dropouts (plan m21 §12 V1, T-HOS-07).
- **Severity**: `Low` (no dropouts in simulation; brief pitch drift after start, a few ms of extra latency, not yet checked on hardware)
- **Component**: `HardwareOutputStreamService` (`src/audio/hardware_output_stream_service/`), `FillLevelDriftController` (`src/dsp_math/fill_level_drift_controller/`), `MasterOutputConstants.TARGET_FILL_MS`
- **Reported During**: Task 21-002A verification (2026-12-09)

#### Observed Behavior
- A 16 kHz or 8 kHz mic is upsampled to the engine rate, so 384–1536 samples reach the output sink per engine block. In simulation, 768–1536-sample blocks start with a 1.5–5k ppm drift excursion that settles in 10–20 s. With 384-sample blocks, the live run started at −3000 ppm and settled within 10 s.
- The loop holds the pre-push fill at its target (20 ms then, 40 ms since `KD-070`), so the average latency grows by about half a block (up to +16 ms with 1536-sample blocks).
- No live test with a real Bluetooth Hands-Free or other low-rate mic yet.

#### Technical Root-Cause Hypotheses
1. Priming cannot know the producer phase, so the loop starts up to half a block off target and the 0.25 Hz acquisition bandwidth turns that into an integrator excursion.
2. The target does not scale with the block length.

#### Workaround
- Use a 48 kHz / 44.1 kHz mic, or a 64/128-sample buffer with a 16 kHz mic.

#### Planned Resolution Path
- After Phase 5: live test with Bluetooth HFP mics (Test Case 20 step 10), scale the priming level and target with the push length, and re-measure with the fill estimator of `KD-010` (resolved 2026-12-09).

---

### `KD-009` — Output Sink Start-Up and Stall Transients (Drift Excursion, Slow Settling, ~15 ms Stall Tolerance)

- **Status**: `Deferred` until Phase 5 is complete (user, 2026-12-09). Mitigated 2026-12-09 by the `loopback_clock_sync.md` §4 guards (plan m21 §12 V7, T-HOS-09 – T-HOS-12).
- **Severity**: `Low` (no audible artefacts measured; slight pitch drift for seconds after a start or a hiccup, and a short dropout after a long DSP stall)
- **Component**: `FillLevelDriftController`, `HardwareOutputStreamService`, `MasterOutputConstants.TARGET_FILL_MS`
- **Reported During**: Task 21-002A verification (2026-12-09)

#### Observed Behavior
- Live (WASAPI shared, Steam Streaming Speakers → Steam Streaming Microphone): the start-up drift excursion is −850 ppm with 128-sample pushes and −3000 ppm with 384-sample pushes, settling within ~10 s.
- Simulation: a 150 ms device stall winds the integrator by ~350 ppm, which decays over ~10 s.
- With the 20 ms target, a DSP-worker stall longer than ~15 ms (GIL, scheduling) causes a 10–20 ms dropout that recovers in one device period. Since 2026-12-29 the target is 40 ms and about 35 ms pass (`KD-070`).

#### Technical Root-Cause Hypotheses
1. The 0.25 Hz acquisition bandwidth turns any priming offset into an integrator excursion that the 0.05 Hz loop then unwinds slowly.
2. The integrator keeps integrating while the device is stalled (no conditional integration).
3. The 20 ms target (plan decision A5) left ~15 ms of stall tolerance; more costs latency (decided with `KD-070`).

#### Workaround
- None needed for speech. Avoid heavy CPU load on the server while streaming.

#### Planned Resolution Path
- After Phase 5: P-only acquisition or conditional integration, and a target calibrated per device period and push length. Re-measure with the fill estimator of `KD-010` (resolved 2026-12-09).

---

### `KD-061` — Echo Canceller Resets Itself on the New Test Speech in the Closed-Loop Test

- **Status**: `Open` (2026-12-21)
- **Severity**: `Medium`
- **Component**: `src/dsp_nodes/aec/echo_cancellation_node/`, `tests/test_dsp/test_aec_closed_loop.py`
- **Reported During**: replacing the old test recording with the six `tests/samples/speaker_*_48k.wav` clips, 2026-12-21

#### Observed Behavior
- `test_continuous_speech_never_makes_the_canceller_start_over` asserts `divergence_resets == 0`, which held on the old recording. On the new clean clips (all three speakers, several 7 s windows) the echo canceller resets itself once or twice at trim `0 dB` and `+5 dB`. The test was marked `xfail` until this is understood.
- Since the blend of `KD-069` (2026-12-29) the clip of the test (speaker 2) causes no reset any more, and its mark is gone. Speaker 1 still causes one reset at both trims, speaker 3 one at `0 dB`.
- At `+5 dB` trim more echo stays in the voice than the test allows (correlation `0.845` of `0.88`, signal-to-noise ratio `5.4 dB` of `6 dB`; since `KD-069` `0.867` and `6.0 dB`); that case of `test_kd002_continuous_speech_stays_clean_in_the_loop` is marked `xfail` too. At `0 dB` it passes.
- The first closed-loop test (`+5 dB` trim, gate and AEC silence the feedback) passes on the new clips.

#### Technical Root Cause
Found on 2026-12-29. The check itself is right: the learning (shadow) filter really is wrong at these moments. It learns from the voice.

- **Which check**: `__m_guard_shadow` in `pbfdaf_echo_canceller.py`. It resets when the smoothed error of the shadow filter stays above `DIVERGENCE_RATIO` (`1.85`) times the smoothed microphone power for `DIVERGENCE_PATIENCE_BLOCKS` (`4`) hops of 2.7 ms.

| Clip, trim | Reset at | Error over microphone in the four hops | Moment |
|---|---|---|---|
| Speaker 1, `0 dB` | 6.88 s | 2.1, 2.4, 2.4, 2.4 | a loud sound of the voice ends (-14 to -32 dBFS) |
| Speaker 1, `+5 dB` | 6.88 s | 2.3, 2.4, 2.2, 2.5 | the same sound |
| Speaker 3, `0 dB` | 7.07 s | 2.1, 2.1, 2.1, 2.1 | 70 ms after the test cuts the voice off |

- **Why the filter is wrong**: in this loop the speakers play the user's own voice, 95 ms late. A held vowel looks like its own echo, so the filter takes part of the voice for echo. Before the resets of speaker 1 the voice is 7 to 13 dB above the echo. The leakage estimate of the learning step counts the voice as echo that is left over and rises to as much as `0.9`, so the filter learns fast from it. While the voice is loud this does not show. When the voice falls, the wrong estimate is louder than the whole microphone.
- **Proof**: the recorded loop played again into a fresh canceller, four windows. As it was: one reset each, echo reduced by 3.3 to 4.9 dB. With the voice taken out: no reset, 17 to 21 dB. With another person's voice, equally loud: no reset, 6.1 to 7.3 dB.
- The same cause keeps the `+5 dB` case above from passing: while the user speaks, only 5.7 dB of the echo is removed (mean of 30 windows).
- **A headset with the own voice on the monitor is hit harder**, also without any echo, because the speaker signal is the user's own voice there too. Measured on the filter alone, monitor 95 ms late, three speakers, 20 s each: `19` to `35` resets; the voice loses 0.2 to 0.6 dB on average and 1.0 to 4.5 dB in the worst second. Without the reset check the loss is the same within 0.2 dB, so the learning costs the voice, not the reset.
- **What a reset does**: it copies the filter in use into the learning one. It is not heard directly. The other guard (`FG_DIV_DECAY`) has often just shrunk the filter in use at these moments, so part of what was learned is lost. In the second after a reset the echo left over is about the same as without the reset in seven of nine windows, and 6 and 8 dB louder in the other two. Two resets while the echo reduction is below 5 dB make `DelayLockSupervisor` look for the delay again.

#### Resolution
- Open, no code changed: no other value is clearly better. Tried on 30 windows of 7 s (three speakers, both trims) and on forced changes of the echo path:

| Change | Resets in 30 windows | Echo removed while speaking | Forced change of the echo path |
|---|---|---|---|
| As it is | 9 | 5.7 dB | 6 dB better after 336 to 640 ms |
| Patience `8` instead of `4` | 2 | 5.7 dB | the same or up to 32 ms later |
| Ratio `2.5` instead of `1.85` | 1 | 5.7 dB | a change to twice the echo is missed: 907 instead of 485 ms |
| Leakage from how error and echo move together (Valin 2007) | 8 | 5.8 dB | the same; speech at `+5 dB` much worse (correlation 0.43 to 0.73) |

- Fewer resets would only hide the cause. A real fix must stop the filter from learning the user's own voice, for example by removing the shape of the voice before learning (PEM-AFROW, **[AEC-14]** in `docs/dsp_research/acoustic_echo_cancellation.md`, section 2.5, left out there on purpose). That changes the golden vectors of the canceller and needs a plan and the maintainer's approval.
- The strict `xfail` on the `+5 dB` case stays: that case still fails (correlation `0.867`, limit `0.88`).

---

### `KD-063` — Room Noise Gets Past Inworld Behind the Gates

- **Status**: `Deferred` (2026-12-22, maintainer decision: works well enough; fix it in the separate Rust version, and only if it is still there)
- **Severity**: `Very Low`
- **Component**: `src/dsp_nodes/denoise/`, `src/dsp_inference/inworld_hop_handler/`, order of the chain
- **Reported During**: manual test of M16 with Inworld, 2026-12-22

#### Observed Behavior
- Quiet static behind and just after words, mostly in the first 3 seconds after the speech gate opens. DPDFNet-8 in the same chain does not show it.

#### Technical Root Cause
- Inworld learns what background noise is from the pauses between words. The noise gate and the speech gate cut those pauses, so it keeps the room noise as part of the voice. The compressor and the output gain then raise what is left to about -39 dBFS.
- Not the cause: dropouts, late blocks or clearing the model memory. An offline replay of the raw track gives the same sound (difference -27 dB), and keeping the memory changes nothing.

| Noise removed (one 19 s recording) | Amount |
|---|---|
| Inworld in the chain, 0.5 to 3 s after the gate opens | 6 to 8 dB |
| Inworld on the untouched microphone signal | mostly 25 to 40 dB |
| DPDFNet-8 in the chain | about 45 dB or more |

#### Workaround
- Use DPDFNet-8, or remove the noise gate and put AI Denoise before the speech gate.

#### Planned Resolution Path
- When the speech gate closes, let the fresh Inworld stream hear up to 1 s of ungated room noise, then rest. In an offline test this removed 11 to 32 dB in the first 3 seconds and 49 dB later.
- It needs the noise gate off in front of it: with the noise gate on, only 6 to 12 dB in the first 3 seconds.
- Check it on more voices and rooms first; these numbers come from one recording.

---

### `KD-064` — Inworld Answers Late a Few Times After It Starts

- **Status**: `Deferred` (2026-12-22, maintainer decision: keep it in mind for the separate Rust version)
- **Severity**: `Low`
- **Component**: `src/dsp_nodes/denoise/inworld_engine/`, `src/dsp_inference/inworld_child_main/`
- **Reported During**: live Inworld test (`tests/validation/test_m16_inworld_live.py`, run by hand with `RA_LIVE_GPU=1`), 2026-12-22

#### Observed Behavior
- In the first 6 seconds after Inworld starts, one block comes late about every 2 seconds. After that it runs clean (half of the blocks are ready within 6.2 to 6.5 ms).
- AI Denoise plays the fail policy for a late block: the untouched microphone, or silence. The live test failed on it several times (2 late blocks) and passed once later the same day.

#### Technical Root-Cause Hypotheses
- Unknown. The code before the M16 review shows the same pattern, so it is not a regression. It is probably the short graphics card stall seen earlier.

#### Workaround
- None needed: it is over a few seconds after the start.

#### Planned Resolution Path
- Look for the cause in the separate Rust version, where the child process and its warm-up are written anew. A longer warm-up is the first thing to try.

---

### `KD-067` — The Total Delay Is Too Long, Mostly Because Silero Needs a Long Lookahead

- **Status**: `Open` (2026-12-28)
- **Severity**: `High` (every user hears it as late voice or lips out of sync; the default chain is far above the agreed 80-160 ms)
- **Component**: `src/dsp_nodes/speech_gate/` (`SileroVadRunner`, `VadInferenceWorker`, `SpeechDecisionEngine`), chain order in `DefaultSettingsFactory`, `src/dsp_nodes/denoise/`
- **Reported During**: user report after the **Total delay** display was added, 2026-12-28

#### Observed Behavior
- The status bar showed about `226 ms` with the default chain (48 kHz, buffer 512). It did not count the `10.7 ms` of Echo Cancellation then, so the total of that run is about `237 ms`.
- That was a test copy with silent stand-ins for the audio devices. Real devices come on top. A microphone counts with what its driver reports if that is more than one block (about `22 ms` measured for a WASAPI microphone, `DSP_SPECIFICATION.md` section 13). A virtual cable adds its output buffer (target `20 ms`, since `KD-070` `40 ms`) and the delay of the device.
- The speech gate still warns that word starts may be clipped, although it holds the voice back for `120 ms`.

#### Expected Behavior
- `80-160 ms` from the microphone to the virtual input, and at most `80 ms` for all lookaheads together with the fastest options (user decision, 2026-12-08).
- Word starts are not cut. A longer delay is better than a cut word (user decision, 2026-12-08).
- Silero stays the detector (the plan for an own model was dropped on 2026-12-29).

#### Where the Delay Comes From

| Part | Delay | Source |
| :--- | ---: | :--- |
| Microphone block | `10.7 ms` | 512 samples |
| Noise gate lookahead | `20.0 ms` | default setting |
| Echo Cancellation | `10.7 ms` | default settings: hop buffer `128` samples, overlap `384` |
| **Speech gate lookahead** | **`120.0 ms`** | default setting |
| **AI Denoise (DPDFNet)** | **`70.7 ms`** | model `50.0`, hop `10.0`, block `10.7` |
| Limiter lookahead | `1.6 ms` | default setting |
| Computing | about `3 ms` | varies |
| **Total** | **about `237 ms`** | sum of the rows, with silent stand-ins |

#### Technical Root Cause
1. **Two waits run one after the other.** The default chain is `input -> gate -> aec -> hpf -> speech_gate -> denoise -> ...`. The voice waits for the detector first, and only then enters the denoiser, where it waits again.
2. **Silero decides only every `32 ms`.** The model accepts exactly 512 new samples at 16 kHz. A word that starts just after a step waits for a whole further step.
3. **Minimum Speech Time is `40 ms`** (`onsetMs`), which costs one more step, `32 ms`, than `0`. The research note (`docs/dsp_research/neural_vad_gate.md`, C3) asked for `0` with neural detectors, but the user approved `40` on 2026-12-08 against finger snaps and key clicks (`DSP_SPECIFICATION.md` section 13).
4. **Silero needs to hear part of the word.** Even without the two points above it is rarely sure within `60 ms`. No setting makes Silero alone work with a lookahead of `20-40 ms`.

Computing time is not the cause: one Silero step takes `0.13-0.36 ms`.

**Added since this was measured (2026-12-29, clicking fixes).** The output keeps `40 ms` ready instead of `20`
(`KD-070`), Windows' device buffer is `50 ms` instead of `20` (`KD-071`), and AI Denoise has a stability buffer of
`20 ms` in new setups (`KD-073`). The last one raises the AI Denoise row to `90.7 ms` and the total to about `257 ms`;
the two output buffers come on top of the table, on the way to the virtual cable.

#### Measurements (2026-12-28, offline)
278 word starts after at least `0.3 s` of silence (LibriSpeech dev-clean with word alignments), the same with MUSAN noise at `10 dB` SNR, and 31 minutes of MUSAN noise alone. The open threshold of each variant was raised until it opened on noise no more often than today (`1.0` per minute), so the rows are comparable.

| How Silero runs | Threshold | Median reaction (clean / noisy) | In time at `80 ms` | at `100 ms` | at `120 ms` |
| :--- | ---: | ---: | ---: | ---: | ---: |
| **Today**: every `32 ms`, Minimum Speech Time `40` | `0.50` | `115 / 124 ms` | `2 / 1 %` | `18 / 12 %` | `64 / 48 %` |
| Every `32 ms`, Minimum Speech Time `0` | `0.63` | `86 / 96 ms` | `42 / 28 %` | `76 / 60 %` | `90 / 80 %` |
| Four staggered copies, one every `8 ms` | `0.74` | `78 / 84 ms` | `57 / 46 %` | `82 / 74 %` | `91 / 87 %` |
| **One copy that also looks every `8 ms`** | `0.69` | `76 / 84 ms` | `63 / 46 %` | `84 / 74 %` | `92 / 87 %` |

- The last variant keeps one running memory, updated every `32 ms`, and uses it for three extra looks at the newest 512 samples in between. It costs four steps instead of one per `32 ms`, about 2 to 5 % of one processor core.
- Keyboard typing and mouse clicks (80 ESC-50 clips, 6.7 minutes) did not open these variants more often than today: 3 openings or fewer against 4. The sample is small.
- Limits: the detector was measured alone, without the level condition, the probability smoothing (`smoothMs`, `20 ms`) and the noise gate, which can add delay. The word starts come from automatic alignments, which can lie before the first audible sound. Compare the rows with each other; do not read a row as the share of words that sound cut.

#### Workaround
- Lower **Lookahead** in the speech gate. Every millisecond comes straight off the total delay, but more word starts are cut.
- Minimum Speech Time `20 ms`, the lowest value (with Silero it acts like `0`), with an open threshold of `0.63` allows about `90 ms` lookahead with nearly the same protection as today (`60 / 44 %` in time against `64 / 48 %`), which saves `30 ms`. Not yet tried with a real microphone; short noises (`KD-018`) must be listened for.

#### Planned Resolution Path
Nothing is approved yet. Each step needs its research note and an approved plan.

| Step | Change | Expected total |
| :--- | :--- | ---: |
| 1 | **Let the waits overlap**: decide where the speech gate is now, but mute after AI Denoise. The denoiser's `70.7 ms` then count as lookahead. Protection stays the same with `50 ms` of own lookahead. | about `167 ms` |
| 2 | **Ask Silero every `8 ms`**, without Minimum Speech Time and with a higher threshold. Lookahead `20 ms`; more word starts in time than today (`77 / 61 %` against `64 / 48 %`). | about `137 ms` |
| 3 | **Check the noise gate's `20 ms`**: let the speech detector listen before it, so that this delay counts as lookahead too. | about `117 ms` |

The expected totals below, and the sums after them, do not have the delays added on 2026-12-29 (see above): the
output reserve alone is `20 ms` larger than assumed here.

Each total includes the steps above it. They are calculated from the table above, not measured, and exclude the output buffer and device delay of the virtual cable, and what a real microphone takes above one block.

Steps 1 and 2 are the recommended pair, but they may not be enough. With the `20 ms` output buffer they come to about `157 ms`, only `3 ms` under the limit of `160 ms`, before any device delay. With a microphone that takes `22 ms`, like the WASAPI one above, it is about `168 ms`, over the limit. Step 3 would bring that to about `148 ms`, still without the delay of the cable's device.

Step 2 drops Minimum Speech Time and with it the protection of root cause 3. Typing and mouse clicks were measured (see above), finger snaps were not.

To settle in the plan:
- The denoiser rests while the speech gate before it is closed (`IUpstreamGateAware`). With the mute after it, it would either run all the time or need another way to rest and wake early enough.
- Without AI Denoise in the chain there is nothing to overlap with. The gate then needs about `90 ms` of its own lookahead, with a total near `136 ms` before the output buffer.
- Users can reorder the chain, so the gate has to work out its lookahead from the delay that really follows it.
- Smoothing and hysteresis have to be tuned again for one decision every `8 ms`.

Rejected: opening at once on any sound and closing when Silero disagrees. It needs no lookahead, but lets the start of every key press and click through, which the gate exists to stop.

**Accepted when**: the default chain shows at most `160 ms` with a real virtual cable, no more word starts are cut than today on the recordings above and on the user's own voice, and typing, clicks and noise open the gate no more often than today.

---

## Potential Defects

A potential defect (PD) is behaviour that is decided for now and is looked at again after review round 7.

| Potential Defect | Severity | Status | Problem |
| :--- | :--- | :--- | :--- |
| `PD-001` | Low | Decided | The Application Presets Use the Researched Ceiling and Whisper Boost |
| `PD-002` | Low | Decided | Debug Files Are Kept: 20 Runs, 500 MB of Captures |
| `PD-003` | Low | Decided | Fractions Are Rounded Where a Whole Number Is Expected |

### `PD-001` — The Application Presets Use the Researched Ceiling and Whisper Boost

- **Status**: `Decided` (2026-12-29), look again after review round 7
- **Severity**: `Low`
- **Component**: `frontend/webapp/src/constants/overarchingPresets.ts`
- **Reported During**: full-tree review round 1 (`DOCS-RESEARCH-01`)

#### What Is So Today
The six presets take `limiter.ceiling` and `comp.whisperBoost` from [`docs/dsp_research/compressor_and_limiter.md`](./docs/dsp_research/compressor_and_limiter.md), section 7.5.

| Preset | Ceiling before | Ceiling now | Whisper boost before | Whisper boost now |
| :--- | :---: | :---: | :---: | :---: |
| `close_balanced` | -1.0 dB | -1.0 dB | 5.0 dB | 4.0 dB |
| `close_noisy` | -1.0 dB | -1.0 dB | 5.5 dB | 2.0 dB |
| `close_construction` | -1.0 dB | -1.5 dB | 6.0 dB | 0.0 dB (off) |
| `far_quiet` | -0.5 dB | -1.0 dB | 8.0 dB | 5.5 dB |
| `far_noisy` | -0.5 dB | -1.5 dB | 7.5 dB | 1.5 dB |
| `broadcast_pro` | -0.5 dB | -1.0 dB | 6.5 dB | 4.0 dB |

The other values of the presets (threshold, ratio, makeup, times) were not changed, also where the table has other ones (`far_quiet` makeup 6.5 dB against 3.5 dB, `far_noisy` 5.5 dB against 3.0 dB). Saved settings keep their values until a preset is chosen again.

#### Why It Was Decided So
The maintainer chose the researched values over marking the table as not used: the old ones lifted whispers and room noise more than the research allows and left less than 1 dB of headroom.

#### What Could Turn Out Wrong
- Quiet speech is heard less well, most in `close_construction` (no lift at all) and `far_noisy` (1.5 dB).
- The table comes from gain arithmetic; no listening test of these presets is recorded.
- With the old makeup and the new boost, a preset is a mix that neither the research nor the old application had.
- In the default chain the limiter stands before the compressor (`KD-076`), so the lower ceiling does not guard the peaks that the compressor adds.

#### What to Check After Round 7
- Speak softly and loudly with every preset, in a quiet and in a noisy room.
- Whether the other compressor values of the table are adopted too, and the outcome of `KD-076`.

---

### `PD-002` — Debug Files Are Kept: 20 Runs, 500 MB of Captures

- **Status**: `Decided` (2026-12-29), look again after review round 7
- **Severity**: `Low`
- **Component**: `src/diagnostics/debug_retention_policy/`, `src/diagnostics/diagnostics_constants/`, `src/app/diagnostics_bootstrapper/`
- **Reported During**: maintainer's decision, 2026-12-29

#### What Is So Today
The folder is `debug_probes/` in the checkout; `--debug-dir` or `SIMPLY_VOICE_DEBUG_DIR` moves it, and only the folder in use is cleaned. MB means 1,048,576 bytes.

| Folder | Holds | Written | Size limit |
| :--- | :--- | :--- | :--- |
| `logs/` | `run-<utc>.log`, older parts `.1` to `.4` | every run that logs something | 10 MB x 5 per run |
| `telemetry/` | `run-<utc>.jsonl` | `--telemetry` | 50 MB per run, then nothing more is written |
| `samples/` | one folder `<utc>-<label>` per capture: WAV files of your voice and room, `manifest.json` | `--telemetry`, on request | 500 MB in total |

What is deleted when:
- **Inside a run**: a full log drops its oldest 10 MB part.
- **At every start**, with or without flags: in `logs/` and in `telemetry/`, each on its own, the files of all runs but the 20 newest (by the time stamp in the name). Files not named `run-<stamp>.*` stay.
- **After every capture**, also a failed one: whole capture folders, the oldest name first, until `samples/` holds 500 MB or less. Nothing checks this at the start.

Is a capture that is in use or named by the user ever deleted?
- The capture just written is never deleted, also when it alone is larger than 500 MB. Only one capture runs at a time, so none is being written while old ones are deleted.
- A label does not protect a capture: it is only the end of the folder name. Every folder in `samples/` counts, also one made or renamed by hand. To keep a capture, move it out of `samples/`.
- The log and trace of the running app carry the newest stamp and stay.
- A file that another program holds open cannot be deleted on Windows. A run file then stays until a later start; of a capture folder the other files go, so half a capture can remain.

Never deleted by the app: `crash_dumps/` (no code writes, reads or counts it) and every file it did not name as above.

Largest total: 500 MB of captures plus 20 runs x (50 MB of logs + 50 MB of traces) = **2,500 MB**, the number the `--telemetry` banner shows. It can be passed: the run being written is a 21st until the next start (up to 100 MB), a new capture lies on top until it is finished (8 taps x 300 s at 48 kHz = 439 MB), and `crash_dumps/` is not counted.

Where the numbers stand: `DiagnosticsConstants` (`RUNS_KEPT`, `SAMPLES_MAX_TOTAL_BYTES`, `DEBUG_MAX_TOTAL_BYTES`, `LOG_MAX_BYTES`, `LOG_BACKUP_COUNT`, `TRACE_MAX_BYTES`, `CAPTURE_MAX_SECONDS`, `CAPTURE_MAX_TAPS`); in words in [`CONTRIBUTING.md`](./CONTRIBUTING.md).

#### Why It Was Decided So
The maintainer keeps the files and these limits: a rare fault can still be looked up some restarts later (captures of 5 minutes, `KD-018`), and the disk use stays bounded.

#### What Could Turn Out Wrong
- Recordings of voice and room stay unencrypted for any length of time: there is no age limit, only the size limit.
- 2.5 GB is much for a user's computer; the app's own start does not tell what the folder holds now.
- A capture that was meant to be kept goes when newer ones fill the 500 MB.
- A second app that runs for a long time on the same folder can lose its log files after 20 newer starts.

#### What to Check After Round 7
- How large `debug_probes/` really is, and whether 20 runs and 500 MB were enough or too much to find faults.
- Whether captures need an age limit or a way to mark one as kept.

---

### `PD-003` — Fractions Are Rounded Where a Whole Number Is Expected

- **Status**: `Decided` (2026-12-29), look again after review round 7
- **Severity**: `Low`
- **Component**: `src/config/numeric_clamp_helper/numeric_clamp_helper.py`
- **Reported During**: full-tree review round 1 (`FUNC-SETTINGS-A-09`)

#### What Is So Today
`NumericClampHelper.s_ParseInt` reads a whole number, also as text, and rounds a fraction with Python's `round` (halves go to the even number: 1.5 and 2.5 both give 2). It reads schema versions, device indexes, buffer sizes, sample rates, window sizes and whole-numbered settings, from files and from the API. So a `schema_version` of 8.6 counts as 9 and is not upgraded from 8, a buffer size of 127.6 is taken as 128 and a device index of 1.5 opens device 2.

#### Why It Was Decided So
The maintainer keeps the rounding: a value that is slightly off is taken over, not refused.

#### What Could Turn Out Wrong
- A client with a calculation error gets no error, and another device or size than it meant.
- A settings file with a fraction as version skips an upgrade step and is then read in the wrong layout.

#### What to Check After Round 7
- Whether a client or a settings file ever sends a fraction.
- If it matters: take only whole numbers for versions, indexes, buffer size and sample rate, and round window sizes in a method that says so in its name.

---

## Resolved Defects

### `KD-001` — Ambient Room Noise Acoustic Feedback Loop Above Stable Input Gain Ceiling (`input -> aec`)

- **Status**: `Resolved` (code complete and automatically verified 2026-12-12 in M11.2 Steps 1–4; live `-6.0 dB` verified; the live `0.0 dB` / `+10 dB` speaker check is in `BACKLOG.md`, as `KD-005` did with TC26)
- **Severity**: `Medium` (Stable up to `-6.0 dB` live after Step 1 `34eaa223`; Steps 2–4 implemented & verified across continuous `DOUBLE_TALK` shift, howl override, and fallback RES tests)
- **Component**: `EchoCancellationNode` (`src/dsp_nodes/aec/echo_cancellation_node/echo_cancellation_node.py`) + `MicInputNode` (`src/dsp_nodes/mic_input/mic_input_node/mic_input_node.py` / `src/dsp_nodes/virtual_output/virtual_output_node/virtual_output_node.py`) + Live Browser/Speaker Monitor (`Mic Input -> Echo Cancellation -> Monitor`)
- **Reported During**: Milestone 09 Manual Live Hardware Verification (2026-11-29)

#### Observed Behavior
- Live `Mic Input -> Echo Cancellation` cancels speaker playback echo cleanly and sounds stable across speech and test bursts when `Mic Input` trim is at or below `-8.0 dB`.
- However, when **`Mic Input` gain (`trim`) is raised above `-8.0 dB`** while actively monitoring `input -> aec` over open desktop speakers (with no external music playing), ambient room noise recirculates through the open acoustic speaker-to-mic loop and becomes **audibly self-oscillating / buzzing** as a feedback tail.

#### Technical Root-Cause Hypotheses
1. **No Noise Gate Yet (`M11` Prioritized Next)** *(historical hypothesis; as of 2026-12-09 the 5-state noise gate is implemented (M11, M11.1) and in the default chain)*:
   Idle room noise enters the mic unattenuated. Until **Milestone 11 (`5-State Noise Gate`)** is implemented, steady low-level microphone hiss and room ambience flow continuously out to the monitor/speakers and back into the microphone.
2. **Low-Level Energy Gating Floor in AEC (`DTD_MIN_REF_ENERGY` / `POST_RES_MIN_ECHO_ENERGY`)**:
   Near silence, recirculating ambient noise can hover near or below `DTD_MIN_REF_ENERGY` (`1e-7`) / `POST_RES_MIN_ECHO_ENERGY` (`1e-8`) or exhibit weak temporal autocorrelation compared to broadband room hiss, allowing low-level residual self-loopback energy to rebuild cleanly when open-loop mic gain pushes loop amplification above `1.0`.
3. **Closed Positive-Feedback Physics on Live Self-Monitoring**:
   While `PbfdafEchoCanceller`'s per-frame orthogonal projection guard strictly guarantees $E_{\text{out}} \le E_{\text{mic}}$ inside the linear echo canceller (`src/dsp_nodes/aec/echo_cancellation_node/echo_cancellation_node.py`), pushing `MicInputNode` trim above `-8 dB` adds net pre-AEC acoustic gain between the speakers and microphone across every round-trip of the live monitor stream.

#### Workaround
- Keep `Mic Input` gain (`trim`) at or below **`-6.0 dB`** (verified live after M11.2 Step 1; `-8.0 dB` was the limit when this was reported) when auditioning `input -> aec` over open speakers.
- Use headphones for continuous live monitoring (as noted in the amber `.aec-loop-warning` banner inside `#ra-node-modal`), or keep live browser monitor **OFF** when testing high microphone trim while recording Dual-Track A/B via `⏺ Rec Solo A/B`.

#### Planned Resolution Path
1. **Milestone 11.1 (`Tasks 11-002A..D` — Implemented)**:
   - Reordered canonical default pipeline to `input -> aec -> gate -> ... -> output` (Schema V3 migration) so `EchoCancellationNode` models a strictly linear echo path and `NoiseGateNode` cleanly closes on residual echo tails without gate-modulated nonlinearity. Reversed on 2026-12-08 (user decision): the default chain is again `input -> gate -> aec -> ...`.
   - Added 4th-order `250 Hz` HPF + 2nd-order `4,500 Hz` LPF voice-band sidechain, `15.0 ms` RMS smoothing, `12 × 200 ms` stationarity-gated Min-Stats anti-latch margin guard, and non-blocking `POST /api/nodes/gate/calibrate` P95 room-floor calibration in `src/dsp_nodes/gate/noise_gate_node/noise_gate_node.py`.
   - Added Cohen & Berdugo (2002) MCRA stationary-noise-transparent dereverb and DTD-gated narrowband howl suppressor in `src/dsp_nodes/aec/echo_cancellation_node/echo_cancellation_node.py`.
2. **Milestone 11.2 (`Loopback Clock Sync & AEC Hardening` — Step 1 Verified Live @ `-6.0 dB`; Steps 2–4 Targeting `0.0 dB` / `+10.0 dB`)**:
   - **Step 1 (`34eaa223`, Implemented & Verified Live)**: Replaced sleep-jittered loopback polling with event-driven WASAPI capture + Silent Render Keeper + Adriaensen QPC DLL/PI controller + Smith-Gossett ASRC (`src/dsp_math/`, `src/audio/loopback_reference_service/loopback_reference_service.py`), lifting clean live speaker echo handling from `-8.0 dB` to **`-6.0 dB`** input gain (`trim`).
   - **Steps 2–4 (Implemented · Automated Verified, Pending Live `0.0 dB` Check)**: Step 2 (`DelayLockSupervisor` adaptive re-unlock in `src/dsp_nodes/aec/delay_lock_supervisor/delay_lock_supervisor.py` & `bulk_delay_estimator.py`) + Step 3 (5-criteria DTD-independent emergency howl override in `closed_loop_howl_suppressor.py` & render-envelope RES fallback in `spectral_post_filter_service.py`) + Step 4 (`KD-003` shadow reset, set-based Schema V3 `_matches_topology()`, and DIP-clean per-node `peak_dbfs`/`rms_dbfs`).

---

### `KD-002` — Live Monitor Into Audible Speakers Causes Cleaned Vocals to Feedback-Loop Onto Themselves

- **Status**: `Resolved` (code complete and automatically verified 2026-12-12 in M11.2 Steps 1–4; live `-6.0 dB` verified; the live `0.0 dB` / `+10 dB` speaker check is in `BACKLOG.md`)
- **Severity**: `Medium` (Echo handled live up to `-6.0 dB` input trim after `34eaa223`; Steps 2–4 targeting `0.0 dB` unity trim implemented & verified in offline suite)
- **Component**: `EchoCancellationNode` (`src/dsp_nodes/aec/echo_cancellation_node/echo_cancellation_node.py`) + `NoiseGateNode` (`src/dsp_nodes/gate/noise_gate_node/noise_gate_node.py`) + `LoopbackReferenceService` (`src/audio/loopback_reference_service/loopback_reference_service.py`) + browser monitor playback (`frontend/webapp/src/audio/BrowserAudioMonitorPlayer.ts`, `frontend/webapp/src/workstation/wsMonitorOutput.ts`; originally `design/mockup/mockup.js`)
- **Reported During**: Post-Milestone 11 Live Monitor & Speaker Feedback Hardware Testing (2026-12-01)

#### Observed Behavior
- When **live Monitor** is enabled and routed to desktop speakers that are audible to the microphone (`Mic Input -> Noise Gate -> Echo Cancellation -> Output -> Browser Monitor -> Speakers -> Mic`), speaking into the microphone causes the **cleaned vocal output** playing from the speakers to be picked back up by the microphone and **feedback-loop onto itself** (audible echo/re-circulation on top of live speech).
- During **Dual-Track A/B Recording** (`⏺ Rec Solo A/B`), live browser monitoring was automatically muted so no feedback loop occurred, causing live monitor output and recorded output to sound noticeably different when using open speakers. **Since Task 21-002A (D6, 2026-12-08) the monitor keeps playing while recording**, so on open speakers the take now contains the same echo the monitor produces. Use headphones (or the server monitor on a headset) while recording.
- Commit `78fbf951` fixed the 100% false-DTD freeze under positive mic trim (`+5 dB`) and the 128-sample DTD coherence lag, significantly improving stability and preventing runaway full-scale howling, but live vocal self-monitoring over audible speakers still exhibits residual vocal feedback-looping.

#### Technical Root-Cause Hypotheses
1. **Self-Monitoring Round-Trip Latency & Closed-Loop Vocal Recirculation**:
   Browser Web Audio monitoring (`BrowserAudioStreamService` + `MonitorRingProcessor` buffering + OS/WASAPI output) introduces ~60–110 ms of round-trip latency. While speaking continuously, the delayed cleaned voice from the speakers overlaps with ongoing near-end speech (continuous double-talk), limiting PBFDAF convergence rate and allowing residual vocal energy to re-enter the mic.
2. **Non-Linear Noise Gate Upstream of AEC (`input -> gate -> aec -> output`)** *(note 2026-12-09: the current default chain is again `input -> gate -> aec -> hpf -> speech_gate -> denoise -> eq -> limiter -> comp -> output`, a user decision (entries 20261208-002/003) that is not re-litigated; this hypothesis stays open for the live re-test)*:
   Because `NoiseGateNode` currently sits upstream of `EchoCancellationNode`, gate `ATTACK`/`RELEASE` gain envelopes non-linearly modulate speaker echo before AEC sees it, and speaker echo above threshold can hold or re-trigger the gate open.
3. **Click-to-Audition Solo Bypass**:
   Opening a node settings popup (`Mic Input` or `Noise Gate`) while Monitor is ON switches live monitoring to Solo Audition (`input` or `input -> gate`), bypassing `EchoCancellationNode` until the popup is closed.

#### Workaround
- Use **headphones** whenever live browser monitoring is enabled.
- When using open desktop speakers, keep live **Monitor OFF** and rely on **Dual-Track A/B Recording** (**Rec Solo A/B** in a node dialog) + the **Compare** tab to audition the true processed signal without acoustic feedback.
- Keep node popups closed during live speaker monitoring so audition stays on `Master Output`.

#### Planned Resolution Path
1. **Milestone 11.1 (`Tasks 11-002B..C` — Implemented)**:
   - Replaced binary shadow freeze with **Valin (2007)** continuous per-bin error-normalized NLMS step, upgraded RES to **WebRTC AEC3** subtractive Wiener filtering, added active-tail non-destructive `BulkDelayEstimator` lock hysteresis + DTD re-lock freeze, and added DTD-gated `ClosedLoopHowlSuppressor` (`src/dsp_nodes/aec/echo_cancellation_node/echo_cancellation_node.py`).
   - Promoted canonical `input -> aec -> gate -> ... -> output` default topology (`Schema V3`, reversed on 2026-12-08, see hypothesis 2), tightened HTTP monitor streaming (`512 -> 256` frames, `2 ms` poll) and `MonitorRingProcessor` (`1536/6144/2048 -> 768/3072/1024`), and added `keepAecOnMonitor` Solo-Audition AEC Guard in `design/mockup/mockup.js`.
2. **Milestone 11.2 (Step 1 Live `-6.0 dB` Verified → Steps 2–4 Targeting `0.0 dB` & `+10.0 dB`)**:
   - Step 1 (`34eaa223`) stabilized loopback timing (`event_driven=True`, QPC DLL/PI, Smith-Gossett ASRC), enabling clean live echo cancellation at `-6.0 dB` `MicInputNode` trim.
   - Steps 2–3 target unity `0.0 dB` input trim live on speakers, with `+10.0 dB` tracked as our future high-gain stretch target.

---

### `KD-003` — `AudioPipelineService.m_reset_all_nodes()` Does Not Reset Audition Shadow Clones

- **Status**: `Resolved` (M11.2 Step 4)
- **Severity**: `Low`
- **Component**: `AudioPipelineService` (`src/dsp_graph/audio_pipeline_service/audio_pipeline_service.py`)
- **Reported During**: S4.2 refactor audit (2026-12-02)

#### Observed Behavior
- The class defined `reset_all_nodes()` twice; Python kept the second definition, which resets the crossfader and every graph node but not the `AuditionShadowPool` clones. The first definition (dead code, removed in S4.2) also reset shadow clones but called a non-existent `graph.list_nodes()`.
- Pinned by `tests/test_dsp_graph/test_reset_all_nodes.py::TestResetAllNodes`.

#### Technical Root-Cause Hypotheses
- Leftover from an earlier refactor; the shadow-pool reset was never wired into the surviving method.

#### Resolution
- **Fixed in M11.2 Step 4**: `AudioPipelineService.m_reset_all_nodes()` calls `AuditionShadowPool.m_reset_all()` alongside resetting all graph nodes and the crossfader (`ParametricCrossfader`), and `AudioNode.m_reset()` was updated to reset telemetry `peak_dbfs`/`rms_dbfs` to `SILENCE_DBFS`. Verified in `tests/test_dsp_graph/test_reset_all_nodes.py::TestResetAllNodes::test_resets_every_graph_node_and_crossfader`, which asserts that live nodes and the active and previous shadow clones are reset. The method was removed later: the app resets all of this with `m_update_sample_rate()` at every audio start, which the test now calls.

---

### `KD-004` — Live Parameter Changes From HTTP Threads Race the DSP Worker (Limiter `lookahead`/`holdMs`/`reactionMode`, AEC `tailMs`)

- **Status**: `Resolved` (M12 Task 12-002B Part 3a)
- **Severity**: `High` (the DSP worker thread died silently; the engine kept reporting `RUNNING` with no audio output)
- **Component**: `AudioNode` parameter setters called from `GraphController.m_update_node` / `SettingsRuntimeHydrator.m_hydrate_runtime` against live nodes; `SafetyLimiter` (`src/dsp_output_controls/safety_limiter/safety_limiter.py`), `SlidingWindowMin` (`src/dsp_math/sliding_window_min/sliding_window_min.py`), `PbfdafEchoCanceller` (`src/dsp_nodes/aec/pbfdaf_echo_canceller/pbfdaf_echo_canceller.py`), `AudioEngineService.__m_dsp_worker_loop` (`src/audio/audio_engine_service/audio_engine_service.py`)
- **Reported During**: M12 Task 12-002B Part 3 research (2026-12-03), found by stress-probing the live HTTP API while audio flowed

#### Observed Behavior
- Dragging (or PUTting with `preview: true`) the limiter `lookahead`, `holdMs`, or `reactionMode`, or the AEC `tailMs`, while audio is flowing raised `ValueError: could not broadcast input array ...` inside the DSP worker thread within roughly `10–90` requests. The worker had no `try/except`, so the thread ended and audio stopped permanently while the engine status stayed `RUNNING`.
- Compressor and Noise Gate parameters, and the other limiter parameters, were exercised the same way and did not fail.

#### Technical Root-Cause Hypotheses
- Setters executed on the HTTP thread resize window and partition arrays (`SlidingWindowMin.configure`, AEC partition buffers) while `process()` on the worker thread was mid-block, so array shapes diverged between two statements of the same block.

#### Resolution
- **Fixed in Part 3a**: node mutations now run through an `INodeCommandExecutor` (`src/audio/i_node_command_executor/i_node_command_executor.py`). `WorkerCommandExecutor` hands each command to the DSP worker over a `queue.SimpleQueue`; the worker drains it before every block and on idle iterations, so live DSP state has a single writer and no lock is taken on the worker. `GraphController.m_update_node` (including rollback), `SettingsRuntimeHydrator.m_hydrate_runtime`, and the `PUT /api/global` mode/device propagation use it; stopped engines run commands inline.
- The worker loop now catches exceptions per block (`dsp_error_count` / `last_error` in `GET /api/state` → `dsp_errors`), so a failing node costs one block instead of ending audio.
- Verified by `tests/test_api/test_live_node_updates_api.py` (`0` lost blocks under live limiter/AEC changes; the same test fails with `70` lost blocks when the worker executor is replaced by inline execution), `tests/test_audio/test_command_executors.py`, and `tests/test_audio/test_engine_command_path.py`.

#### Follow-ups From the Whole-Milestone Code Review (2026-12-03, all resolved, one commit each)
- **Remaining live mutations moved onto the executor (finding 1)**: `GraphController.m_update_edges`, `m_set_audition`, `m_calibrate_gate`, and the edge/audition/shadow-pool steps of `SettingsRuntimeHydrator.m_hydrate_runtime` also ran on HTTP threads; they now run on the worker. `tests/test_api/test_live_graph_commands_api.py`.
- **Ownership-aware detach (finding 4)**: a stale worker that outlived the `m_stop()` join could detach its restarted successor, silently restoring this race; `m_detach_worker(worker)` is now keyed by thread identity and the stale worker exits. `tests/test_audio/test_command_executors.py`, `tests/test_audio/test_engine_command_path.py`.
- **Rejected updates no longer reset DSP (finding 5)**: `AudioNode.m_apply_parameter_batch` validates the whole batch first (compressor and limiter pre-validate); other nodes roll back by value without `m_clear_parameters()`/`m_reset()`. `tests/test_dsp/test_atomic_parameter_updates.py`. Remaining: gate and AEC do not pre-validate, so a rejected batch briefly applies earlier keys before the value-only restore.
- **Apply-then-persist for `PUT /api/global` (finding 6)**: the document is persisted only after the live nodes accepted the change, with a best-effort engine reconfigure revert. `tests/test_api/test_global_update_consistency.py`.
- **Hydration failures are surfaced (finding 7)**: `StateStoreConstants.NODE_APPLY_TIMEOUT_S = 2.0` bounds every executor call in `m_hydrate_runtime`; a failure returns `nodes_applied=false` and `PUT /api/settings` / `POST /api/settings/reset` answer HTTP 500 (the document stays persisted so the client can retry). `tests/test_api/test_settings_hydration_failure_api.py`.
- **Limiter `reactionMode` is a preset (finding 8)**: timing defaults apply only when the mode changes; a full-state echo no longer blocks them (dossier `limiter_node_validation.md` §5). Residual: a mode change carrying timing identical to the current timing is treated as an echo.
- **Compressor reset and upward detector (finding 9)**: `CompressorNode.m_reset()` calls `super().m_reset()` and republishes idle meters; the upward RMS detector now tracks the sidechain every block, removing a late whisper lift of up to `7.1 dB` at `100 ms` after a toggle (dossier `compressor_node_validation.md` §5).
- **Failing-node containment (finding 10)**: `AudioNode.m_process` contains node exceptions (limiter falls back to a hard clamp at full scale, others pass through), a per-node circuit breaker trips after `8` consecutive failures, and `GET /api/state` keeps `dsp_errors` and adds `dsp_health`. Before this a deterministic node fault dropped about `950` blocks per second while the engine reported `RUNNING`. `tests/test_dsp_core/test_node_fault_containment.py`, `tests/test_audio/test_engine_fault_containment.py`, `tests/test_api/test_dsp_health_api.py`. The `dsp_health` display shipped in M12 Task 12-002B Part B (`f4fb30c6`, `RaPanelComp`/`RaPanelLimiter` health UI); this residual is closed.
- **Residuals closed by Task 12-003 (2026-12-12)** ([`docs/plans/m12_003_kd004_residual_plan.md`](./docs/plans/m12_003_kd004_residual_plan.md)):
  - **Batch pre-validation (residual 1, fixed)**: root cause was that the base `AudioNode.m_validate_parameter` accepts every key, so nodes without an override got no pre-validation. `NoiseGateNode` and `EchoCancellationNode` now pre-validate through side-effect-free `Gate_Parse_Param` / `Aec_Parse_Param`, which their setters reuse. The new contract test also caught `MicInputNode` and `VirtualOutputNode` (no pre-validation either); they now pre-validate through new `GainStage.m_validate_gain_db` / `m_validate_smooth_ms` and `CeilingCap.m_validate_cap_db`. A rejected batch now applies nothing, bumps no version and resets nothing, with no snapshot restore needed. Standing gate for every implemented node: `tests/test_dsp/test_parameter_batch_atomicity_contract.py` (a new node without a contract row fails).
  - **Limiter `reactionMode` echo heuristic (residual 2, accepted)**: kept as a documented limitation (user decision 2026-12-10): a mode change carrying timing identical to the current timing is treated as an echo.
  - **Engine paths (residual 3, audited, no change)**: `AudioEngineService.m_reconfigure` stops and joins the worker under the lifecycle `RLock` before reallocating buffers and calls `LoopbackReferenceService.m_update_sample_rate` only while the worker is stopped. Loopback arming/retargeting runs under the loopback `RLock` while the worker pulls lock-free; the window is one in-flight block whose pull helpers are exception-contained. Gate calibration starts on the worker via the executor; `m_consume_calibration_result` reads and clears one tuple reference on the HTTP thread, which can only lose a result if a second calibration completes in between (impossible: each lasts at least `500 ms` and starts through the executor). Probes found no failure: `tests/test_api/test_live_engine_reconfigure_race_api.py` (8 reconfigure + loopback toggle + calibration cycles over HTTP under live audio, `0` DSP errors, worker alive) and `tests/test_audio/test_loopback_rearm_race.py` (retarget/disarm/rate change against a lock-free paced-tone pull; also traps exceptions the service would contain: none, all samples finite and in range). Exploratory run: about `2.9 M` lock-free reads against 45 full retarget/rate cycles, no hidden exception.
  - **Reads on HTTP threads (residual 4, accepted)**: `m_get_node` copies the parameter dict with `dict(...)` (a single C-level copy under the GIL) and telemetry is read from snapshots, so reads stay on HTTP threads (plan D2).
- **M12 code review follow-ups (fixed 2026-12-13)**:
  - **Inline commands vs. engine lifecycle (residual 3 reopened, fixed)**: with no worker attached, `WorkerCommandExecutor.m_execute` ran commands inline on any HTTP thread with no lock, while `m_start` reset every node (`Audio_Reset_Engine_Buffers` → `m_update_sample_rate`) on the lifecycle thread and `m_attach_worker` did not wait for running inline commands. A `PUT /api/nodes/aec {tailMs}` during a reconfigure could reallocate AEC partitions while they were being reset. Inline commands now run under one re-entrant inline lock; `m_attach_worker`, the detach drain and the new `m_run_exclusive` (used for buffer/node-rate reallocation) take the same lock. Lock order: engine lifecycle lock → inline lock; commands never take the lifecycle lock. Test: `tests/test_audio/test_command_executor_lifecycle_lock.py`.
  - **Swallowed output-stage failures (fixed)**: `SafetyLimiter`, `GainStage` and `CeilingCap` catch their own exceptions and return `False`, which `PeakLimiterNode`, `VirtualOutputNode`, `MicInputNode` and `PassthroughAudioNode` ignored, so a failing safety stage passed unlimited audio with healthy DSP health. The nodes now raise on `False`, so the block is contained, counted and (limiter) hard-clamped. Test: `tests/test_dsp/test_limiter_fail_safe.py`.
  - **Saved settings with one bad value (fixed)**: hydration ignored the batch result, so one invalid saved value silently dropped the node's whole config (params, enabled, mode) while reporting success. `PUT /api/settings` now validates every node's parameters and answers `400` before saving; startup and import hydration drop only the invalid keys, apply the rest and warn (`MSG_SAVED_PARAMS_REJECTED`). Test: `tests/test_api/test_settings_param_validation_api.py`.
  - **Breaker never closed for AEC / mic input / virtual output (fixed)**: their `m_reset` overrides skipped `super().m_reset()`. Disabled nodes are no longer reported as bypassed or failing, and faults of the audition clones feeding the monitor are reported as `<node id> (audition)`. Test: `tests/test_dsp_graph/test_fault_health_scope.py`.

---

### `KD-005` — Live Limiter `lookahead`/`holdMs`/`reactionMode` Change Lets Peaks Through the Ceiling

- **Status**: `Resolved` (M12 Task 12-002B Part 3b); live hardware re-test deferred to `BACKLOG.md` (MANUAL_TESTING_PLAN.md Test Case 26 part D, M12 finished 2026-12-13)
- **Severity**: `High` (output reached `+4.7 .. +6.2 dBTP` against a `-1.0 dBTP` ceiling, i.e. above digital full scale)
- **Component**: `LimiterGeometryCoordinator.m_reconfigure_windows` (`src/dsp_output_controls/limiter_geometry_coordinator/limiter_geometry_coordinator.py`), `SafetyLimiter` (`src/dsp_output_controls/safety_limiter/safety_limiter.py`), `PeakLimiterNode` (`src/dsp_nodes/limiter/peak_limiter_node/peak_limiter_node.py`)
- **Reported During**: M12 Task 12-002B Part 3 research (2026-12-03), measured single-threaded with no race

#### Observed Behavior
- With a continuous `+9.5 dBFS` tone, changing `lookahead` (`1.5 -> 3.0 ms` or `1.5 -> 0.5 ms`) or `reactionMode` (`fast -> smooth`) mid-stream raised the output true peak to `+4.74` / `+6.20` / `+4.74 dBTP` (ceiling `-1.0`). `holdMs`, `truePeak`, `release`, and `ceiling` changes did not overshoot in the same test.

#### Technical Root-Cause Hypotheses
- `m_reconfigure_windows` clears the sliding-minimum and box-smoother history, but the delay line still holds loud audio that the new windows never analyzed, so those samples emerge unlimited.
- A plain reset-and-resume fix is also insufficient: the abrupt cut from full-scale audio to silence rings in the `4x` true-peak filter and measured `-0.85 dBTP` (`180 Hz`) and `-0.40 dBTP` (`11 kHz`) against the `-1.00` ceiling. A fade-in alone gave no improvement; a `>= 0.5 ms` fade-out before the reset plus a fade-in after it held every swept case at `-1.00 dBTP`.

#### Resolution
- **Fixed in Part 3b**: `SafetyLimiter` now *stages* a window-geometry change (`lookahead`, `holdMs`, `truePeak`, and therefore the `reactionMode` preset that sets all three) and applies it as a transition driven by the new `GeometryFadeSequencer` (`src/dsp_output_controls/geometry_fade_sequencer/geometry_fade_sequencer.py`, phases in `src/dsp_output_controls/enums.py`): a `1.0 ms` linear output fade-out (research minimum `0.5 ms`; `LevelStageConstants.LIMITER_GEOMETRY_FADE_MS` / `LIMITER_MIN_GEOMETRY_FADE_MS`), the window, delay-line, release and true-peak rebuild at the exact null (`LimiterGeometryCoordinator.m_advance_phase`), a silent hold for the new latency while the emptied delay line refills, and a `1.0 ms` fade-in on the re-emerging audio.
- Setters still report the requested value immediately, while `m_get_latency_samples()` and the active true-peak detector (`LimiterGeometryCoordinator.m_active_true_peak`) stay on the old alignment until the null, so no block is ever processed with mismatched windows and delay. Node mutations already arrive on the DSP worker single-writer path (`WorkerCommandExecutor` drains its queue before every block), so the transition is armed between blocks and runs sample-exact inside `m_process_inplace`; the ramp tables are built in `m_configure`, so nothing is allocated per block.
- A request whose derived geometry is unchanged (the GUI's full-state echo, or `holdMs` inside the true-peak floor) never arms a transition, so steady-state processing is untouched: the pre-fix output vectors reproduce byte-for-byte.
- The refill hold goes beyond the researched fade pair: a restore ramp spent on the silent refill left the first re-emerging sample at full gain, which measured `27x` the tone's own sample-to-sample step at `180 Hz` (an audible click). With the hold the largest step across the whole transition is `0.73x` the pre-change maximum.
- Measured after the fix (`+9.5 dBFS` tone, `-1.0 dBTP` ceiling, independent `4x` probe): `lookahead 1.5 -> 3.0 ms`, `1.5 -> 0.5 ms` and `reactionMode fast -> smooth` at `180 Hz`, `3 kHz`, and `11 kHz` all hold `-1.00 dBTP` (this worktree's pre-fix reproduction measured `+4.71 .. +9.73 dBTP`). A `60`-case sweep (`5` frequencies x `3` target lookaheads x `4` change instants) has a worst case of `-0.996 dBTP` at `11 kHz`, where the restore ramp's own modulation adds `0.004 dB`. `8 / 44.1 / 96 / 192 kHz`, block sizes `32 .. 1024` (bit-identical outputs across block sizes), and back-to-back changes `0 .. 96` samples apart all hold `-1.00 dBTP`.
- Verified by `tests/test_dsp_output_controls/test_geometry_fade.py` (`12` ramp shape, phase order, re-arm continuity, overrun and configuration cases), `tests/test_dsp_output_controls/test_safety_limiter_live_geometry.py::TestSafetyLimiterLiveGeometry` (`9` cases: ceiling across live `lookahead`/`holdMs`/mode-timing changes, staging and latency hand-over, no-op changes never ducking, sample-exact block-size invariance, `truePeak` staging, `m_reset()` applying staged geometry, and the recorded pre-fix steady-state vector), and `tests/test_dsp/test_limiter.py::test_live_reaction_mode_change_holds_the_ceiling` / `::test_live_lookahead_change_holds_the_ceiling`. Full suite `457 / 457`.

---

### `KD-006` — Monitor Output Target Selection Is Ignored; Live Monitor Always Plays on the OS Default Device

- **Status**: `Resolved` (Task 6-004, 2026-12-08); verified live by the user 2026-12-12 (`MANUAL_TESTING_PLAN.md` Test Case 19)
- **Severity**: `Medium` (no audio loss, but the setting looks functional and is not; users with headphones and speakers can't keep the monitor off the speakers without changing the Windows default device, which also feeds KD-002)
- **Component**: `RaSettingsDevices.vue` (`#ra-cfg-phones`), `BrowserAudioMonitorPlayer` (`frontend/webapp/src/audio/BrowserAudioMonitorPlayer.ts`), `settingsEdit.ts`, `pipelineDefaults.ts`
- **Reported During**: User live hardware check, Global Settings → Monitor Output Target = `Headphones (Sony INZONE H9)` (2026-12-08)

#### Observed Behavior
- Selecting any entry in **Monitor Output Target (Browser Web Audio)** and pressing OK has no audible effect: the live monitor keeps playing on the browser's / Windows' default output device.

#### Technical Root-Cause Hypotheses
1. **The dropdown is a mockup leftover**: `#ra-cfg-phones` lists three hardcoded strings (`Browser Page Output (OS Default)`, `Headphones (Sony INZONE H9)`, `Focusrite Scarlett 2i2`), not the machine's real output devices.
2. **The selection is persisted but never applied**: `applyGlobalPopup()` writes `globalState.phones` and syncs it to the server as `phones` / `monitor_device_name`, but nothing reads it back on the client.
3. **The player has no sink routing**: `BrowserAudioMonitorPlayer.prepareAudioContext()` always connects to `audioCtx.destination` and never calls `AudioContext.setSinkId()`.
4. **Never scoped**: Milestone 06 Task 6-003 specified playback on the "active OS output device" only; no task covered per-device monitor routing.

#### Workaround
- Set the wanted device as the Windows default playback device (or the per-app output for the browser in Windows *Volume mixer → App volume and device preferences*) before enabling Monitor.

#### Resolution
- **Fixed in Task 6-004** ([`docs/plans/m06_monitor_output_device_plan.md`](./docs/plans/m06_monitor_output_device_plan.md) v1.1): `MonitorOutputDeviceCatalog` lists real `audiooutput` devices (`enumerateDevices()`, with a one-click **Show device names** permission request), `BrowserAudioMonitorPlayer.setOutputDevice()` applies `AudioContext.setSinkId()` on every context creation and live on **OK**, and `wsMonitorOutput.ts` re-applies the saved label on settings load/import/reset and on `devicechange`. The device label stays the persisted value (no server change). A missing device or a rejected `setSinkId` plays on the OS default with one toast; Firefox/Safari disable the dropdown with a note.
- Verified by the frontend gate (`check:standards`, `typecheck`, `build`); verified live by the user 2026-12-12 (`MANUAL_TESTING_PLAN.md` Test Case 19). Test: `frontend/webapp/tests/monitorDevice.test.ts`.

---

### `KD-007` — `POST /api/devices/refresh` Stops the Microphone Stream Without Telling the Engine

- **Status**: `Resolved` (2026-12-20, together with `KD-011`; the maintainer had deferred it on 2026-12-09 with "note it and skip"; found by code review during the Task 21-002A verification)
- **Severity**: `Medium` (the engine would keep reporting running while no audio flows; only scripts or tools that call the endpoint can trigger it)
- **Component**: `SoundDeviceBackendProvider.m_refresh_backend` (`src/audio/sound_device_backend_provider/`), `DeviceController.m_refresh_devices`, `AudioEngineService`
- **Reported During**: Task 21-002A verification (plan `docs/plans/m21_virtual_input_output_plan.md` §12)

#### Observed Behavior
- After `POST /api/devices/refresh` the device list is re-scanned, but the engine's microphone input stream has been freed by PortAudio. The engine state does not change.

#### Technical Root-Cause Hypotheses
1. `m_refresh_backend` calls `sd._terminate()` / `sd._initialize()` to re-enumerate devices. `Pa_Terminate` closes every open PortAudio stream, including the engine's input stream.
2. Task 21-002A closes and re-opens the output sinks around the refresh (`before_refresh` / `after_refresh`), but nothing does the same for the input stream.

#### Workaround
- Stop and start the engine after a device refresh, or restart the server to pick up newly connected devices.

#### Resolution
- `POST /api/devices/refresh` now runs through `InputReconnectPass.m_run_refresh`: the engine's input is closed on purpose before the rescan (status `INPUT_LOST`) and the mic is reopened by name afterwards. The webapp calls it from the **↻ Refresh devices** button (`KD-011`).
- Not reproduced live on hardware; see `BACKLOG.md`. Plan: [`open_defects_sweep_2026-12-20_plan.md`](./docs/plans/open_defects_sweep_2026-12-20_plan.md) section 6.

---

### `KD-010` — Output Fill Loop Aliases the Device Period When Mic and Device Periods Match (Thinner Safety Margin)

- **Status**: `Resolved` 2026-12-09 (simulation-verified; live confirmation in manual Test Case 20 pending). Fix: plan `docs/plans/m21_output_fill_estimator_plan.md`, research `docs/dsp_research/output_fill_estimator.md`.
- **Severity**: `Medium` (no dropouts in simulation, but the minimum post-read margin can fall to ~5 ms)
- **Component**: `FillLevelDriftController` (`src/dsp_math/fill_level_drift_controller/`), `HardwareOutputStreamService.m_push_block` / `m_audio_callback`
- **Reported During**: Task 21-002A verification (2026-12-09)

#### Observed Behavior
- On WASAPI the mic and the output device usually both run 10 ms periods. The loop samples the ring fill at push time, so the device's read sawtooth aliases into its error signal. As the clocks slip, the measured fill drifts with a beat period of about N/(skew·fs) (50 s at 200 ppm), and the loop tracks the alias.
- Simulation: the drift estimate is off by up to the true skew, the fill swings by up to half a device period, and the minimum post-read margin is 5–16 ms, with no xruns.

#### Technical Root-Cause Hypotheses
1. `FillLevelDriftController` smooths `ring.m_available_read()` sampled at push time (EMA 0.2 s) instead of the timestamped sawtooth-free estimate the research prescribes (`docs/dsp_research/loopback_clock_sync.md` §3.4, Adriaensen 2012).

#### Workaround
- None needed; the margin stays positive in simulation.

#### Planned Resolution Path
- Done: `ConsumerPhaseFillEstimator` (est = fill + (0.5 − φ)·N from the timestamp of the last device read, published under a seqlock) feeds the PI loop. Simulation: worst drift error 4–7 ppm (was up to 1453), minimum post-read margin ≥ 10.3 ms (was 5.2), 0 xruns at 0/±50/±200/±500 ppm. Tests T-CPF-01 – 03, T-HOS-13.

---

### `KD-011` — No Refresh Button Next to the Output Device List

- **Status**: `Resolved` (2026-12-20; reported by the user, 2026-12-10)
- **Severity**: `Low`
- **Component**: Webapp output device list (`frontend/webapp`), `POST /api/devices/refresh` (see `KD-007`)
- **Reported During**: Test environment session (2026-12-10)

#### Observed Behavior
- The output device list has no refresh control. A device connected after page load (for example a virtual cable) does not appear until the page or server is restarted.

#### Resolution
- The output picker has a **↻ Refresh devices** button. The server closes the microphone stream for the rescan and reopens it by name (`InputReconnectPass.m_run_refresh`), so the engine's state stays true; this also resolved `KD-007`.
- Audio pauses for a moment during a refresh. A real-hardware check is a step of manual test case 25 (`BACKLOG.md`).
- Plan and evidence: [`open_defects_sweep_2026-12-20_plan.md`](./docs/plans/open_defects_sweep_2026-12-20_plan.md) section 6. Tests: `tests/test_api/test_input_reconnect_pass.py`, `frontend/webapp/tests/outputRouting.test.ts`.

---

### `KD-012` — Install Fails on Clean Python 3.12+ (`deepfilternet`); Silero VAD Unavailable on Python 3.15 (`onnxruntime`)

- **Status**: `Resolved` (2026-12-20). `deepfilternet` and the Docker Rust stage are gone, the Python limits are set, and Python 3.15 runs on the heuristic detector with a visible note until ONNX Runtime ships `cp315` wheels
- **Severity**: `Medium`
- **Component**: `requirements.txt`, `pyproject.toml` (`requires-python`, dependencies, ruff/mypy/black targets), `Dockerfile` (`rust-wheels` stage), CI matrices (`.github/workflows/tests.yml`), `src/dsp_nodes/speech_gate/vad_runner_factory/`
- **Reported During**: Python version support research, scratch venvs 3.12.16 / 3.13.18 / 3.14.10 / 3.15.2, wheel-only installs (2026-12-10)
- **Target support range**: Python 3.12.0 to 3.14.x required; 3.15.x preferred.

#### Observed Behavior
- `pip install -r requirements.txt` fails without a Rust toolchain on **every** supported Python version: `deepfilternet 0.5.6` needs `DeepFilterLib 0.5.6` (last release 2023-08), which ships Windows wheels only for cp38 to cp311. It also pins `numpy<2.0` and `packaging<24`, which conflict with the numpy 2.x stack.
- On Python 3.15, `onnxruntime` (1.32.0, latest) has no `cp315` wheel, so it cannot be installed. `VadRunnerFactory.s_CreateWithFallback` then silently uses `HeuristicVadRunner` instead of Silero (verified: 3.12.10 / 3.14.10 load Silero, 3.15.2 falls back to heuristic). Only the node card shows the active detector.
- Everything else works: the test suite passes on 3.13 (742 passed, 6 skipped), 3.14 (742 passed, 6 skipped) and 3.15 (736 passed, 12 skipped: Silero tests skip without `onnxruntime`); ruff, pyrefly and the docs drift check are clean on 3.15. All other runtime, dev and training packages have 3.15 wheels.
- `pyproject.toml` still declares `requires-python = ">=3.10"`, but numpy 2.5 and scipy 1.18 need 3.12 or newer.

#### Technical Root-Cause Hypotheses
1. `deepfilternet` upstream is unmaintained and is not imported anywhere in `src/`; it is a dead dependency.
2. Microsoft has not published ONNX Runtime wheels for CPython 3.15 yet (neither PyPI nor the nightly feed).

#### Workaround
- Use Python 3.12 to 3.14 and install `requirements.txt` without `deepfilternet` (as the Dockerfile and `requirements-ci.txt` already do).

#### Planned Resolution Path
1. Remove `deepfilternet` from `requirements.txt` and `pyproject.toml`, and drop the Dockerfile `rust-wheels` stage (reverses the 2026-12-08 "keep deepfilternet, build in Docker" decision; needs user sign-off). Future AI denoise: run a DeepFilterNet3 ONNX export through `onnxruntime`.
2. Set `requires-python` to `>=3.12`, ruff target `py312`, mypy `3.12`, black targets `py312`-`py314`; add 3.13 and 3.14 to both CI matrices.
3. Python 3.15, pending a user decision: either block it (`<3.15` + installer message) or allow it with `onnxruntime; python_version < "3.15"` and a startup/UI warning that Silero is unavailable. Close this item once ONNX Runtime ships `cp315` wheels and Silero loads on 3.15.

#### Done 2026-12-20
- `requires-python` `>=3.12`, `AppMetadata` minimum 3.12, mypy 3.12, black 3.12 to 3.14. `onnxruntime` only below Python 3.15, so Python 3.15 installs and runs on the heuristic detector, which the node card shows (`KD-016`). Remove the marker when ONNX Runtime publishes `cp315` wheels.
- `deepfilternet` removed from `requirements.txt` and `pyproject.toml`; the Docker `rust-wheels` stage is gone and the image builds without it (checked in WSL). Setup scripts simplified. This reverses the decision of 2026-12-08; git can restore it.
- Ruff stays on `py310` (a py312 target needs a PEP 695 refactor of `ServiceResult`).
- Plan: [`open_defects_sweep_2026-12-20_plan.md`](./docs/plans/open_defects_sweep_2026-12-20_plan.md) section 7.

---

### `KD-013` — Unhandled `WinError 10053`/`10054` Tracebacks & Unbounded Keep-Alive Threads on Browser Disconnect

- **Status**: `Resolved` (2026-12-10)
- **Severity**: `Low` (stderr noise and lingering idle worker threads; server process stayed up and continued serving new connections)
- **Component**: `SimplyVoiceHttpRequestHandler` (`src/api/simply_voice_http_request_handler/simply_voice_http_request_handler.py`), `HttpControlServerService` (`src/api/http_control_server_service/http_control_server_service.py`), `HttpServerConstants` (`src/api/http_server_constants/http_server_constants.py`)
- **Reported During**: Workbench PC live run (`main.py -w 8765 -hl --test-env`, Windows + Zen Browser, 2026-12-10)

#### Observed Behavior
- Closing the browser window while tabs were connected to `http://127.0.0.1:8765` printed unhandled `ConnectionAbortedError: [WinError 10053]` and `ConnectionResetError: [WinError 10054]` tracebacks to `stderr` from `socketserver.py` → `http/server.py` (`BaseHTTPRequestHandler.handle` → `handle_one_request` → `rfile.readline(65537)`).
- Idle HTTP/1.1 keep-alive connections also held `ThreadingHTTPServer` worker threads blocked indefinitely because no socket timeout was set.
- `do_*` and `m_send_bytes_response` error handlers caught exceptions without setting `self.close_connection = True`, risking HTTP/1.1 keep-alive reuse of a broken/partially-written socket.

#### Technical Root-Cause Hypotheses
1. `SimplyVoiceHttpRequestHandler` sets `protocol_version = "HTTP/1.1"`, so `BaseHTTPRequestHandler` leaves `close_connection = False` and loops in `handle()` waiting on `rfile.readline(65537)` with `timeout = None`.
2. When a browser window closes abruptly, it tears down open loopback keep-alive sockets with TCP RST/abort (`WinError 10054`/`10053`). Stdlib `BaseHTTPRequestHandler.handle_one_request()` only catches `TimeoutError`, so `ConnectionError` propagates to `socketserver.BaseServer.handle_error()`.

#### Resolution
- Added `HttpServerConstants.KEEP_ALIVE_TIMEOUT_SECONDS = 15.0` and bound `timeout` (`ClassVar[float | None]`) on `SimplyVoiceHttpRequestHandler` and via `HttpControlServerService(keep_alive_timeout_s=...)` so idle keep-alive sockets close cleanly instead of parking threads indefinitely.
- Overrode `SimplyVoiceHttpRequestHandler.handle_one_request()` (added `"handle_one_request"` to `StandardsConfig.EXEMPT_STDLIB_OVERRIDES`) to catch `(BrokenPipeError, ConnectionAbortedError, ConnectionResetError, TimeoutError)` and set `self.close_connection = True` silently.
- Set `self.close_connection = True` on exception paths in `do_GET`, `do_POST`, `do_PUT`, `do_DELETE`, `do_HEAD`, `do_OPTIONS`, and `m_send_bytes_response`, and added `Cache-Control: no-cache, no-store, must-revalidate` to `do_HEAD`.
- Verified by regression tests in `tests/test_api/test_server.py` (`test_abrupt_keep_alive_disconnect_emits_no_stderr_traceback`, `test_idle_keep_alive_connection_times_out_cleanly`, `test_handler_disconnect_and_write_failure_close_connection`, and `HEAD` no-store check).

---

### `KD-014` — Wildcard `Access-Control-Allow-Origin: *` on REST, Monitor PCM and Static Responses

- **Status**: `Resolved` (2026-12-20; found while building M04 Task 4-001, where the new routes were made same-origin only and the older ones were left unchanged on purpose)
- **Severity**: `Low` (loopback bind by default; matters when a browser page from another origin or a DNS-rebinding host talks to `127.0.0.1:8765`)
- **Component**: `SimplyVoiceHttpRequestHandler` (`m_send_json_response`, `m_send_bytes_response`, `do_OPTIONS`, `__m_stream_browser_monitor_pcm`, recording WAV delivery)
- **Reported During**: M04 plan review, 2026-12-10 (`docs/plans/m04_telemetry_stream_plan.md` decision D7)

#### Observed Behavior
- Every REST JSON response, the static assets, the PCM monitor stream and the recording downloads send `Access-Control-Allow-Origin: *`, and `do_OPTIONS` answers pre-flights for any origin. Any web page open in the user's browser can therefore read state or control the pipeline through `fetch()` while the app runs.

#### Resolution
- Every `/api/*` route, the PCM monitor stream and the recording downloads check Host and Origin through `HostOriginGuard` (403 for a foreign one). No response carries an `Access-Control-` header any more; OPTIONS answers with `Allow` only.
- Change to know: reaching the app by a LAN address is refused (allowed names: `localhost`, `127.0.0.1`, `::1`, the configured `--http-host`). Docker on the same machine through `localhost` keeps working.
- Plan and evidence: [`open_defects_sweep_2026-12-20_plan.md`](./docs/plans/open_defects_sweep_2026-12-20_plan.md) section 4. Tests: `tests/test_api/test_http_origin_guard_all_routes.py`.

---

### `KD-015` — Electrical-Wiring-Like Static and Crackle on Workbench Mic Input (`in_ring` Overruns at 128-Sample Blocks)

- **Status**: `Resolved` (fix implemented 2026-12-12; the live re-test on the workbench PC, Test Case 8 at `512`, then `1024` or `2048`, is in `BACKLOG.md`)
- **Severity**: `High` (about 29% of mic audio was dropped before recording or audition, so every take was unusable on the affected PC)
- **Component**: `BufferSizePreset` (`src/audio/enums.py`), `AudioEngineService` input ring (`src/audio/audio_engine_service/`), `DeviceDiscoveryService` / `AudioDeviceInfo` (`src/audio/`), `EngineControlController` (`src/api/engine_control_controller/`), `SettingsRuntimeHydrator` (`src/config/settings_runtime_hydrator/`), `RaSettingsBuffer.vue` (`frontend/webapp/src/components/`)
- **Reported During**: Workbench PC live run (HyperX QuadCast, Windows 11, Ryzen 5 4600G, Python 3.11.9, `origin/main` `3eed8de7`, 2026-12-10)

#### Observed Behavior
- The mic sounded clean in Teams and in the Windows "Listen to this device" test. In Simply Voice it had a harsh hum or buzz, like faulty wiring, plus rhythmic crackle and choppy speech.
- Telemetry at `buffer_size = 128` (deadline `2666.67 us`): median DSP time `3172 us`, p95 `5580 us`, **78%** of blocks over the deadline, and about **110 `in_ring` overruns per second**.
- `raw.wav` showed 303 step discontinuities exactly at `idx % 128 == 127`.

#### Root Cause
- The Python DSP chain has a fixed cost per block, so at 128 samples it cannot keep up on this CPU. The input ring overflows and drops about 224 samples from each 10 ms WASAPI burst.
- Each drop cuts out the zero crossing of the quiet 50 Hz room floor (`-46.6 dBFS`) and splices `+0.007` directly onto `-0.007`. This turns an inaudible smooth hum into a square-wave buzz with strong broadband harmonics.
- The UI only offered `64`, `128` and `256` samples, so the user could not pick a block size the CPU could sustain.

#### Resolution
- `BufferSizePreset` now covers all 8 powers of two from `64` to `8192`. The webapp shows them on an 8-step slider (`#ra-cfg-buffer`) with a per-value *Choose when / Avoid when* card.
- Rings now scale with block size so that large blocks cannot overrun or deadlock: `in_ring = max(4096, 4 × block)`, hardware output `32768` at `8192`, browser monitor `32768`, loopback `65536`, and `MonitorRingProcessor` `65536`.
- When the input device changes, the app applies that microphone's recommended buffer size, taken from its PortAudio input latency via `BufferSizePreset.s_ForLatency` (a 10 ms WASAPI mic gets `512`). This happens on `PUT /api/global` without an explicit `buffer`, in the Settings and Mic Input pickers, and on a fresh install. A manual choice always takes precedence afterwards.
- Tests: `tests/test_audio/test_buffer_size_presets.py`, `tests/test_api/test_buffer_size_api.py` and `tests/integration/test_buffer_size_auto_match_integration.py`. The integration test runs the full default chain at `512` and `8192` and checks for zero overruns.
- **Landing note**: the fix was first committed on 2026-12-10 on the local worktree branch `feat/buffer-size-slider`. It was never merged or pushed, so the workbench PC still had only the 3 old options after pulling. On 2026-12-12 the commit was rebased onto `main` with regenerated deck data and webapp build, and then pushed (`5d80212d`).

---

### `KD-016` — Speech Gate Silently Runs the Loudness Heuristic When the Silero Model Is Missing

- **Status**: `Resolved` (2026-12-20). Setup is automated by `setup.ps1` / `setup.sh` (2026-12-12), and the node card and popup now show when a fallback detector runs. The Visual C++ runtime check on the workbench PC still needs the maintainer's hardware (backlog).
- **Severity**: `Medium` (the speech gate does not do its job: keyboard clicks, snaps and other transients pass as speech)
- **Component**: `ModelAssetLocator` / `OnnxSessionHost` / `HeuristicVadRunner` (`src/dsp_nodes/speech_gate/`), setup documentation, speech-gate advanced settings in the webapp
- **Reported During**: Workbench PC (Python 3.11.9) after the KD-015 fix, 2026-12-12; the same symptom on the development PC on 2026-12-08 (agent memory entry 008)

#### Observed Behavior
- Advanced settings showed Silero VAD as the backend, but keyboard clicks, finger snaps and other loud sounds opened the gate as speech.
- The workbench telemetry (`worklab_diag.json`) reported `vad_backend: "heuristic"` and `model_loaded: false`.

#### Root Cause
- The Silero weights are git-ignored and must not be redistributed (M13 Q2). They are downloaded only by `tools/model_fetcher`, and the README listed that step as *optional*.
- When the model is missing, the gate falls back to a level heuristic that cannot tell a loud transient from speech. Nothing in the UI shows that the fallback is active.

#### Resolution / Planned Direction
- Done: `setup.ps1` / `setup.sh` download and verify the model and check that onnxruntime opens it. `run.ps1` / `run.sh` run setup by themselves when the model or the venv is missing, or the requirements changed. `run.ps1 status` reports the active speech-gate backend.
- Follow-up (2026-12-12): on the workbench, `setup.ps1` stopped at the final check with only `Traceback (most recent call last):`. Windows PowerShell 5.1 turns the first stderr line of a native command into a terminating error when `2>&1` is used under `ErrorActionPreference=Stop`, so the rest of the message was lost. Setup now captures native output with a temporary `Continue` and prints the whole traceback.
- The likely root cause on that PC is a missing Microsoft Visual C++ runtime. onnxruntime needs `msvcp140.dll`, which Python does not ship, so the import fails with `DLL load failed while importing onnxruntime_pybind11_state`. Setup now checks for the runtime DLLs and installs `Microsoft.VCRedist.2015+.x64` with `winget` when they are missing or when that error appears, then runs the check again. To be confirmed on the workbench.
- Done (2026-12-20): the popup notice (Basic and Advanced) names the detector that runs, and the node card shows `<detector> (fallback)` in amber when the chosen detector's model is not loaded. Plan: [`open_defects_sweep_2026-12-20_plan.md`](./docs/plans/open_defects_sweep_2026-12-20_plan.md) section 5.

---

### `KD-017` — Backend Does Not Recover When the Microphone Is Unplugged and Plugged Back In

- **Status**: `Resolved` (2026-12-12). Manual hardware test (Test Case 25) deferred to [`BACKLOG.md`](./BACKLOG.md).
- **Severity**: `High` (all processing stops until the app is restarted)
- **Component**: `AudioEngineService` input stream (`src/audio/audio_engine_service/`), `SoundDeviceManagedStream`, `DeviceDiscoveryService` (PortAudio device list), `ReconnectSupervisor` (reconnect thread, output side only)
- **Reported During**: User report, 2026-12-12

#### Observed Behavior
- Unplugging the microphone and plugging it back in does not bring the audio back. The engine keeps reporting `RUNNING`, but no input arrives, and only restarting the app recovers it.

#### Root Cause
- Nothing watches the input stream. `AudioEngineService` opens the mic once in `m_start()` and never checks it again. The reconnect pass added for the output sinks (`OutputRoutingController.m_retry_failed`) covers only the master and monitor outputs.
- The engine config stores only the PortAudio **device index**. After a replug, PortAudio's device list is stale until it is re-initialised (`m_restart_backend_and_scan()`), and the index can change, so reopening the same index would not find the mic either.

#### Resolution / Planned Direction
- Watch the input: a stream that reads inactive, or delivers no callbacks for a timeout, counts as lost. The engine status should report that the mic is lost instead of `RUNNING`.
- On the existing reconnect thread: refresh the device list (closing and reopening the output sinks the way `m_run_refresh` already does), find the saved mic **by name**, and restart the engine on its new index. Back off while the mic is absent.
- Surface the state in `/api/health`, telemetry and a UI toast.

#### Fix (2026-12-12)
- New engine status `AudioEngineStatus.INPUT_LOST`; `AudioEngineService.m_stop(end_status)` ends in it, and `m_reconfigure` also restarts an engine whose mic was lost.
- `InputReconnectPass` (`src/audio/input_reconnect_pass/`) runs on its own `ReconnectSupervisor` thread (`input-reconnect`, every 2 s, backing off to 30 s while attempts continue). While the engine runs, two passes in a row without a new processed block mean the stream died: the engine stops with `INPUT_LOST` and the mic's name is kept. While lost, each pass re-initialises PortAudio through `OutputRoutingController.m_run_refresh` (output sinks closed and reopened around the scan), finds the mic by name and restarts the engine on its new index. A failed reopen goes back to `INPUT_LOST`; a manual Stop or a new mic choice ends the wait.
- `/api/health` and `/api/state` report `engine_status: "INPUT_LOST"`; the webapp shows a toast when the mic is lost and when it is back. The runtime log gets `DEVICE` entries for both.
- Tests: `tests/test_api/test_input_reconnect_pass.py` (healthy mic, stall detection, absent mic, replug on a shifted index, failed reopen, manual stop and shutdown), `frontend/webapp/tests/bridgeStart.test.ts` (one toast per loss and return).

---

### `KD-018` — Speech Gate Misjudges Quiet Sounds: Whispers Stay Out, Random Quiet Noise Gets In and Is Made Loud

- **Status**: `Resolved` (2026-12-20). The detector-model part is an accepted limit of Silero (2026-12-08); the own model that was to lift it was dropped on 2026-12-29. Fixed: Minimum Speech Time bypass (2026-12-14) and the whisper preset resetting a raised `minLevelDb`. Measured and documented: the compressor gap is a tuning limit (section 8 of the sweep plan)
- **Severity**: `Medium` (whispered and quiet speech is cut, so the compressor's make-up gain and `whisperBoost` cannot lift it; quiet noise that slips through is lifted instead)
- **Component**: `SileroVadRunner`, `SpeechLevelGate`, `SpeechDecisionEngine` (`src/dsp_nodes/speech_gate/`); upstream `NoiseGateNode` (`src/dsp_nodes/gate/noise_gate_node/`); chain order (`speech_gate` sits before `limiter` and `comp`)
- **Reported During**: User report, live use with Silero loaded (`backend: silero_onnx`), 2026-12-13

#### Observed Behavior
- Quiet speech and whispers are not detected as speech, so the speech gate does not open.
- The intended use (whisper into the mic and let the compressor make it louder) does not work: the compressor sits after the speech gate (`input -> gate -> aec -> hpf -> speech_gate -> eq -> limiter -> comp -> output`) and never receives the whisper.
- The opposite also happens (user report, same day): now and then the gate opens on a quiet non-speech noise, although it is not speech and should fail the Minimum Speech Time (`onsetMs`). The limiter and compressor then make that quiet noise loud.

#### Expected Behavior (reference setup: streamer in a room that is not silent)
The maintainer's saved chain is the reference setup for a streamer without a quiet room. Before AI denoise and EQ exist, it must:
1. Output whispers, normal speech and yells at the same level.
2. Let no room noise through outside the gated speech windows.
3. Keep room noise limited inside those windows too.

#### Reference Settings Snapshot
`test_env` profile, every node in Basic mode, `48 kHz`, buffer `2048`. Saved `2026-12-13 16:26 UTC`; the speech gate was retuned at `16:38 UTC` (preset `custom`, onset `80 ms`, hangover `300 ms`). Each debug capture's manifest records the exact settings it ran with.

| Node | Preset | Values that matter here |
| :--- | :--- | :--- |
| Mic input | `far` | M-Track Line 1/2, trim `+5 dB` |
| Noise gate | `far_noisy` | open `-35.8 dBFS` / close `-39.8 dBFS` (Peak), sidechain `280-4500 Hz`, floor `-40 dB`, attack `1.8 ms`, hold `60 ms`, release `120 ms`, lookahead `20 ms`, `autoFloorMargin` on |
| Echo cancellation | `dereverb_only` | AEC strength `0`, dereverb `55`, RT60 `500 ms` |
| High-pass | `heavy_desk` | `110 Hz`, `24 dB/oct` |
| Speech gate | `custom` (from `whisper_sensitive`) | Silero, on/off `0.35` / `0.22`, onset `80 ms` (was `40`), hangover `300 ms` (was `450`), min hold `200 ms`, lookahead `200 ms`, smoothing `20 ms`, `minLevelDb -35 dBFS` |
| Limiter | `broadcast_master` | ceiling `-1 dB`, true peak on |
| Compressor | `uniform` | `whisperBoost 7 dB`, `yellTame 70 %`, `targetVol 0`, knee `8 dB` |
| Output | `boost` | gain `+2 dB`, cap `-0.5 dBFS`, to VB-Cable |

#### Technical Root-Cause Hypotheses
Not yet measured on a capture. In the snapshot above, three stages can each keep a whisper out:
1. **Silero misses whispers.** The pinned model is the Silero v6.3 file (upstream commit `446da2a`, 2026-11-26; the code and several docs still call it "v5"), the newest release, so there is no newer Silero to upgrade to. Whispered speech has no voicing (no pitch, noise-like spectrum), and Silero is trained mostly on voiced speech. This limit was accepted on 2026-12-08.
2. **The speech gate's level condition.** `minLevelDb` is `-35 dBFS` (default `-50`). While the gate is closed, `SpeechLevelGate.m_apply` forces the speech probability to `0.0` below that level, so even a confident Silero hop cannot open the gate. The compressor research puts quiet whisper RMS at `-38` to `-32 dBFS`, so a whisper sits at or under this threshold. The `whisper_sensitive` preset does not change `minLevelDb`.
3. **The noise gate before it.** The noise gate opens at `-35.8 dBFS` peak (closes at `-39.8`). Its sidechain measures only `280-4500 Hz`, which leaves out much of a whisper's energy. `autoFloorMargin` can raise the threshold further. When closed it attenuates by `40 dB`, so a whisper that does not open it reaches the speech gate about `40 dB` quieter, far under `minLevelDb`, whatever the VAD does.
4. **Onset timer.** The open threshold is `0.35`, and `onsetMs` needs the probability above it for that long in a row. Whisper probabilities that hover around the threshold may keep resetting the timer.

A second gap stands behind the gate. Even when a whisper gets through, the compressor's Basic macros cannot bring it up to speech level. The estimate below uses the `DSP_SPECIFICATION.md` §6.1 formulas and the snapshot's compressor settings. It has not been measured.
- Upward compression starts at a fixed `-24 dBFS` and adds at most `whisperBoost` dB (`12` max). A whisper at `-35` to `-40 dBFS` comes out about `9-13 dB` below normal speech (`-18 dBFS` in, about `-17` out). Yells come out within about `3 dB` of speech, so the downward side already meets criterion 1.
- Raising a whisper also raises the room noise under it by the same gain. Only the upward floor (`UPWARD_FLOOR_DB` `-50 dBFS`, no boost below `-60`) keeps quiet room noise from being lifted. Without AI denoise, that floor is what bounds criterion 3.

#### Findings (2026-12-13)
- **Room noise, measured live** (`/api/nodes/*` telemetry, silence): mic input about `-48` to `-50 dBFS` RMS with peaks near `-39 dBFS`. The noise gate's ambient floor estimate is `-47.8 dBFS`, so its open threshold (`-35.8`) sits only about `4 dB` above the room's peaks. The room noise RMS lies inside the compressor's upward band (above `-50 dBFS`), so any room noise that passes the gates is boosted like a whisper.
- **Silero on a louder non-speech stretch, measured live**: input about `-35 dBFS` RMS, noise gate open, speech-gate level `-36` to `-38 dBFS`, Silero probability `0.0`. What the sound was is unknown, so this neither confirms nor rules out hypothesis 1.
- **Confirmed: Minimum Speech Time is bypassed in the live (async) mode.** The live engine runs the VAD on its worker thread (`AudioEngineService` starts it). Each audio block, `SpeechDecisionEngine.m_run` reads only the newest Silero probability but passes the time of every hop finished since the last block (`__m_on_hop(p, hops)` → `fsm.m_step(p, hop_ms * hops)`). With two hops in one block, a single `32 ms` hop counts as `64 ms`, and hops between two block reads are never checked. At buffer `2048` / `48 kHz` every third block carries two hops (`1, 1, 2`). Reproduced with `SpeechGateStateMachine` (onset `40 ms`): one hop whose smoothed probability reaches `0.35` goes to `ACTIVE` in a two-hop block, and to `ONSET_DEBOUNCE` → `SILENT` in a one-hop block. With `smoothMs 20` that takes a raw Silero value of about `0.44` or more in that hop. At onset `80 ms` two such reads are needed, but the hop between them is skipped. The probability smoother also advances only one hop per block. Once open, the gate stays open at least `minHoldMs + hangoverMs` (`500 ms` now), and the `200 ms` lookahead lets the sound before the trigger through as well.
- **Why the noise comes out loud** (estimate, §6.1 formulas): a noise at `-35 dBFS` gets about `+6 dB` upward boost, `+3 dB` make-up and `+2 dB` output gain, about `+11 dB` in total. The compressor cannot tell such noise from a whisper.
- A false open still needs the speech-gate level at or above `minLevelDb` (`-35 dBFS`) at that moment. Short, quiet-sounding noises (clicks, rustles) with peaks above both `-35.8 dBFS` thresholds can meet it.
- **5-minute capture, 2026-12-13 17:39-17:44** (`--dev --telemetry`, taps raw / hpf / speech_gate / output, settings as in the snapshot): 6 openings. Every one began the same way. The noise gate was closed, so the speech gate's input sat near `-85 dBFS`. A short sound then opened the noise gate, the speech-gate input jumped about `60 dB` within one block to `-22` to `-30 dBFS`, and Silero's smoothed value rose to `0.36`-`0.91` for one or two block reads. Four of the six opened at `0.36`-`0.48`, just over the `0.35` threshold. The VAD worker dropped no frames, and its decision latency stayed at `32-33 ms`.
- **Silero is erratic on these sounds.** The same captured audio was replayed through the app's own detector path (`VadInferenceWorker`: resampler, 512-sample framer, Silero) at 16 hop phases, `2 ms` apart:
  - With the noise gate (the real speech-gate input), the highest value near one event ranged from `0.05` to `0.87` depending only on the phase; near another, from `0.14` to `0.84`.
  - Without the noise gate (raw mic through the same high-pass), the same sounds scored `0.5`-`0.98` at most phases.
  
  Silero's recurrent state changes the result too: a replay started 4 s before an event did not match the live value. So whether such a sound opens the gate is close to chance. That matches the report that it never repeats on demand.
- User report: a hiccup, moving the keyboard, putting the phone down and drinking water have each triggered a false open. None of them does it every time.
- Not a cause: Silero's cold-start outputs (`0.49`, `0.32`, `0.23` on room noise for the first three hops after a reset) fall inside the gate's `10`-hop warm-up.

#### Findings (2026-12-14)
- **Offline replay of the two 5-minute captures** (16 hop phases per event, the app's detector path; tool and tables in the KD-018 research dossier):

  | Variant | Window 1: opens per 16 phases, events 1-6 | Window 2 (no live opens): mean opens per pass |
  | :--- | :--- | :--- |
  | Live code, onset `80 ms` | 11, 9, 15, 16, 3, 9 | 2.69 |
  | Per-hop fix, onset `80 ms` | 10, 9, 14, 16, 3, 9 | 2.75 |
  | Per-hop fix, onset `128 ms` | 9, 3, 13, 16, 3, 8 | 2.44 |
  | Per-hop fix, onset `160 ms` | 6, 0, 13, 16, 1, 7 | 1.50 |

- The per-hop fix alone barely changes the false-open count at onset `80 ms`: most of these sounds keep Silero above the threshold for three hops or more. It is still a real defect, and with it fixed `onsetMs` means what it says.
- A longer onset cuts false opens (`160 ms`: about `44 %` fewer in window 2), but at buffer `2048` the gate's own onset-clip check needs a lookahead of at least `onset + 2 hops + inference + one block (43 ms) + 7 ms`. For onset `160 ms` that is about `275 ms`, so with the current `200 ms` lookahead word starts would be clipped. Onset therefore stays at `80 ms`, which fits under `200 ms`.

#### Workaround
None meets the reference setup. Each option trades room noise for whispers:
- Speech gate: set `minLevelDb` to `-80` (level condition off) or near the whisper level, and raise the sensitivity.
- Noise gate: lower its threshold under the whisper level, or bypass it while whispering.
- Speech gate in `observe` mode or bypassed: the compressor gets the whisper, but noise between words passes too.

All three break criterion 2, because room noise at whisper level then passes too.

#### Done 2026-12-20
- The `whisper_sensitive` preset sets `minLevelDb` back to `-50 dBFS` (hypothesis 2). A test shows a confident detector at `-42 dBFS` staying shut with `minLevelDb -35` and passing with the whisper preset. Hypotheses 3 and 4 are settings and an earlier fix.
- The compressor gap, measured on the real node: a whisper at `-38 dBFS` comes out `11.3 dB` below speech at `whisperBoost 7` (reference setup) and `7.7 dB` at the slider maximum `12`; raising the limit to 24 would give `5.9 dB` and lift room noise inside speech windows by `23 dB`. So `whisperBoost 12` is the advice for whispers, and no code change is made. Pinned by `tests/test_dsp/test_compressor_whisper_gap.py`.
- Hypothesis 1 (the detector model) stays: it is a property of Silero. Whether the reference setup now passes whispers needs the maintainer's room and microphone (`BACKLOG.md`). Details: [`open_defects_sweep_2026-12-20_plan.md`](./docs/plans/open_defects_sweep_2026-12-20_plan.md) section 8.

#### Planned Resolution Path
- Measure first: record whisper, speech and yell takes in the noisy room with `--dev`. Per hop, read the raw Silero probability, the speech gate input level, the noise gate state and the compressor gain. That shows which stage closes the gate and how far the whisper output falls short.
- **Done (2026-12-14): Minimum Speech Time bypass.** The VAD worker thread now queues every hop's probability in a preallocated lock-free queue (`HOP_QUEUE_CAPACITY` 256; a full queue drops the new hop and counts it in telemetry `vad_hops_dropped`). Each audio block the decision engine drains the queue and runs the level condition, smoother, warm-up and state machine once per hop with that hop's own probability and duration, as synchronous mode already did. Regression tests (`tests/test_dsp/test_speech_gate_async_hops.py`): one hop above the threshold never opens the gate at onset `80 ms` for block sizes of 1-4 hops and `2048`; two hops (`64 ms`) do not open it and three (`96 ms`) do; the smoother steps once per hop. Against the old engine they fail: a lone spike opened the gate at 3-hop blocks, and a real `96 ms` run was missed at `2048` blocks because skipped hops reset the onset timer.
- Then plan a fix (needs plan approval and the DSP research gate). The acceptance test is the three criteria above, checked on that capture. Candidates:
  - Gate: a whisper preset that lowers `minLevelDb` and the noise gate threshold together.
  - Gate: a level-normalised detector input for the VAD only (the audio path unchanged).
  - Compressor: a larger or level-tracking upward range so whispers reach speech level, while the upward floor keeps room noise down.

---

### `KD-019` — Milestone 12 Second Code Review: Output Fallback, Settings Lockout, Engine Stop Races, Health Scope

- **Status**: `Resolved` (2026-12-14, automated tests; no hardware check needed)
- **Severity**: `High` (F1 weakened the last output stage; F4 and F5 allowed two writers of live DSP state)
- **Component**: `VirtualOutputNode`, `MicInputNode`, `SettingsRuntimeHydrator`, `WorkerCommandExecutor`,
  `AudioEngineService`, `PipelineFaultSummary`, `PeakLimiterNode`
- **Reported During**: Code review of `bde46e03`, 2026-12-13

Twelve findings (F1-F12) with the fix plan: [`docs/reviews/m12_code_review_2026-12-13.md`](./docs/reviews/m12_code_review_2026-12-13.md).

#### Resolution
All twelve are fixed, each with a regression test. One accepted trade-off (F5): a DSP worker that never returns
from a block now needs an app restart, where the engine used to start a second worker beside it.

---

### `KD-020` — High-Pass Filter Runs at the Wrong Slope After a Reset Drops a Waiting Slope Change

- **Status**: `Resolved` (2026-12-19, Task 10-002; automated tests, listening check in TC18 step 10)
- **Research**: [`hpf_slope_latch_reset.md`](./docs/dsp_research/hpf_slope_latch_reset.md)
- **Severity**: `Medium` (the UI and telemetry showed a slope the audio did not have)
- **Component**: `src/dsp_math/high_pass_slope_crossfader/high_pass_slope_crossfader.py`
- **Reported During**: M10 code review, 2026-12-19 ([`docs/reviews/m10_code_review_2026-12-19.md`](./docs/reviews/m10_code_review_2026-12-19.md), F1)

#### Observed Behavior
- Run the engine, stop it, step **Slope** `18 -> 24 -> 6 dB/oct`, start it again. The panel and telemetry showed `6 dB/oct`, but the gain at fc/2 was `-24.09 dB` (the 24 dB/oct filter) instead of `-6.99 dB`.

#### Technical Root Cause
- A slope change that arrives during a fade waits for the fade to end. `m_reset` and `m_configure` cleared the waiting change without applying it.

#### Resolution
- Both methods now give the waiting slope to the active filter before clearing it. 0 of 256 slope sequences end wrong (before: 180).
- Tests: T-REV-03, T-INT-05, T-HSX-06, T-BYP-18.

---

### `KD-021` — Node Bypass: Thump When Switched Back On, Click When Bypassed

- **Status**: `Resolved` (2026-12-19, Task 10-002; automated tests, listening check in TC18 step 9)
- **Research**: [`hpf_bypass_transients.md`](./docs/dsp_research/hpf_bypass_transients.md) · **Design**: [`m10_002_click_free_bypass_plan.md`](./docs/plans/m10_002_click_free_bypass_plan.md)
- **Severity**: `Medium`
- **Component**: `src/dsp_core/audio_node/audio_node.py` (first reported for the high-pass filter only)
- **Reported During**: M10 code review, 2026-12-19 ([`docs/reviews/m10_code_review_2026-12-19.md`](./docs/reviews/m10_code_review_2026-12-19.md), F2)

#### Observed Behavior
- **Switched back on**: `hpf`, `limiter`, `aec`, and `gate` / `comp` with lookahead, played old sound, with a peak of up to `0.81` out of silence.
- **Both directions**: clicks of up to `0.7 dBFS` above 1 kHz on loud bass, in `hpf`, `gate`, `comp`, `limiter` and `aec`. The limit is `-50 dBFS`.

#### Technical Root Cause
- `AudioNode.m_process` returned the input directly while a node was off. The node's memory froze and was replayed later, and the output changed from processed to unprocessed sound within one sample.

#### Resolution
- `AudioNode` now drives an `IBypassTransition`. The five nodes install `BypassCrossfader`: a 20 ms fade in both directions, with old audio cleared (`m_prepare_resume`) and delays refilled before a node comes back.
- Measured after the fix: clicks at `-53.1 dBFS` or lower, silence stays silent.
- Tests: T-BYP-01 to 22, T-REV-04, 05, 09, T-INT-02.
- Not covered: `KD-023`, `KD-024`.

---

### `KD-022` — High-Pass Presets Keep the Old Resonance in Advanced Mode

- **Status**: `Resolved` (2026-12-19; manual check in TC18 step 11)
- **Research**: [`hpf_preset_q_completeness.md`](./docs/dsp_research/hpf_preset_q_completeness.md) · **Fix**: [`code_review_fixes_2026-12-19_plan.md`](./docs/plans/code_review_fixes_2026-12-19_plan.md)
- **Severity**: `Medium`
- **Component**: `src/dsp_nodes/highpass/hpf_preset_catalog/hpf_preset_catalog.py`, `frontend/webapp/src/constants/nodePresets.ts`, `frontend/webapp/src/constants/overarchingPresets.ts`
- **Reported During**: M10 code review, 2026-12-19 ([`docs/reviews/m10_code_review_2026-12-19.md`](./docs/reviews/m10_code_review_2026-12-19.md), F3)

#### Observed Behavior
- In Advanced mode with **Q** at `2.0`, every high-pass preset boosted its cutoff frequency by `+6.02 dB` instead of cutting it by `3.01 dB`.

#### Technical Root Cause
- The presets set only `cutoff` and `slope`. The Q slider's `0.05` steps also skipped the neutral `0.707`.

#### Resolution
- All three filter presets and all six whole-pipeline presets set `qFactor: 0.707`. The slider step at `0.70` now selects `0.707`.
- Tests: T-REV-06, T-REV-07, T-REV-10.

---

### `KD-023` — Speech Gate, Mic Input and Virtual Output Click When Bypassed

- **Status**: `Resolved` (2026-12-20)
- **Severity**: `Low`
- **Component**: `SpeechGateNode`, `MicInputNode`, `VirtualOutputNode` (they keep `HardBypassSwitch`)
- **Reported During**: Task 10-002, 2026-12-19

#### Observed Behavior
Click above 1 kHz on loud bass, worst direction (limit `-50 dBFS`):

| Node | Click |
| :--- | :--- |
| `speech_gate` | `-5.1 dBFS` |
| `input`, default trim / `+3 dB` / `-6 dB` | `-27.6` / `-14.4` / `-10.7 dBFS` |
| `output`, `0 dB` / `+3 dB` gain | none / `-13.7 dBFS` |

#### Technical Root Cause
- These nodes switched between two blocks. They were left out of Task 10-002 because blending the speech gate pressed push-to-talk again after a bypass (fixed since, `KD-025`), and because a test required the bypassed mic input to deliver the raw signal at once.

#### Resolution
- `speech_gate`, `input` and `output` use `BypassCrossfader`. After a bypass the speech gate sends the key release at once and does not press again while it fades out; on switching on it comes back closed and empty (`m_prepare_resume`, `KD-036`).
- Decision: the raw-signal rule of the mic input now reads "after 20 ms".
- Worst click after the fix: `speech_gate` -59.5, `input` -65.9 or better, `output` -74.0 dBFS (limit -50).
- Plan and evidence: [`open_defects_sweep_2026-12-20_plan.md`](./docs/plans/open_defects_sweep_2026-12-20_plan.md) section 3. Tests: `tests/test_dsp/test_bypass_click_contract.py`, `tests/test_dsp/test_speech_gate_hook_state.py`.

---

### `KD-024` — Rewiring or Soloing a Node Again Replays Old Sound

- **Status**: `Resolved` (2026-12-20)
- **Severity**: `Low`
- **Component**: `src/dsp_graph` (`AudioPipelineService`, `AuditionShadowPool`)
- **Reported During**: Task 10-002, 2026-12-19

#### Observed Behavior
Loud 40 + 150 Hz signal, node removed for 8 blocks, then back with silence at the input. Peak of the output:

| Node | Wired out and back in | Solo off and on |
| :--- | :-: | :-: |
| `hpf` | `0.81` | `0.20` |
| `limiter` | `0.78` | `0.17` |
| `aec` | `0.78` | `0.78` |
| `gate`, `comp` (no lookahead) | `0` | `0` |

The speech gate had the same problem after rewiring; it is fixed (`KD-036`).

#### Technical Root Cause
- Same as the thump in `KD-021`: a node that is not processed keeps its old memory. Here the node stays enabled and the graph stops calling it, so the bypass transition never sees a change.

#### Resolution
- A node that returns to the chain or to the solo selection resumes as after a bypass (`AudioNode.m_resume_after_gap`, `IBypassTransition.m_force_resume`), so `m_prepare_resume()` clears its old audio and the output fades in over 20 ms. Plan: [`open_defects_sweep_2026-12-20_plan.md`](./docs/plans/open_defects_sweep_2026-12-20_plan.md) section 2.
- Tests: `tests/test_dsp_graph/test_resume_after_gap.py`, `tests/test_dsp_math/test_bypass_crossfader.py`.

---

### `KD-025` — Re-Enabling a Bypassed Speech Gate Presses Push-to-Talk in Silence

- **Status**: `Resolved` (2026-12-19)
- **Severity**: `High`
- **Component**: `src/dsp_nodes/speech_gate/speech_gate_node/speech_gate_node.py`
- **Reported During**: branch code review, 2026-12-19 · **Fix**: [`code_review_fixes_2026-12-19_plan.md`](./docs/plans/code_review_fixes_2026-12-19_plan.md)

#### Observed Behavior
- Bypass the speech gate while speaking, stop speaking, switch it back on: push-to-talk was pressed again at once.

#### Technical Root Cause
- Bypass released the key but kept the decision logic in the speaking state.

#### Resolution
- The first bypassed block forgets the decision and releases the key (`m_release_vad`), as unwiring the node already did. The first version of this fix let noise and old sound through on return; see `KD-036`.
- Tests: `tests/test_dsp/test_speech_gate_hook_state.py`.

---

### `KD-026` — Push-to-Talk Stays Pressed When the Engine Stops With a Stuck Audio Thread

- **Status**: `Resolved` (2026-12-19)
- **Severity**: `High`
- **Component**: `src/audio/audio_engine_service/utils.py`, `src/app/speech_gate_api_wiring/`
- **Reported During**: branch code review, 2026-12-19 · **Fix**: [`code_review_fixes_2026-12-19_plan.md`](./docs/plans/code_review_fixes_2026-12-19_plan.md)

#### Observed Behavior
- If the audio thread did not end within the stop timeout, `active:false` was never sent.

#### Technical Root Cause
- `Audio_Retire_Worker` returned before `m_stop_async_workers`, the only step that released the key.

#### Resolution
- The push-to-talk hook treats the speech sources as gone while a stopping audio thread still owns them, and releases the key at its next poll. The node workers are stopped through `WorkerCommandExecutor.m_post` when the thread ends.
- Tests: `tests/test_audio/test_engine_stale_worker_handoff.py`, `tests/test_api/test_speech_hook_engine_state.py`, `tests/test_audio/test_ownership_aware_detach.py`.

---

### `KD-027` — Audio Stays Off After a Device Change Hits a Stuck Audio Thread

- **Status**: `Resolved` (2026-12-19)
- **Severity**: `Medium`
- **Component**: `src/audio/audio_engine_service/audio_engine_service.py`
- **Reported During**: branch code review, 2026-12-19 · **Fix**: [`code_review_fixes_2026-12-19_plan.md`](./docs/plans/code_review_fixes_2026-12-19_plan.md)

#### Observed Behavior
- The change failed with "try again in a moment", but the second try only stored the settings and did not start audio.

#### Technical Root Cause
- The failed stop left the status `ERROR`, so the engine no longer knew that it had been running.

#### Resolution
- The status is now `INPUT_LOST`: a retry restarts audio, and the reconnect watcher restarts it without one. A stop by the user cancels this.
- Tests: `tests/test_audio/test_engine_stale_worker_handoff.py`.

---

### `KD-028` — One Bad Saved Value Changes Other Values of the Same Node

- **Status**: `Resolved` (2026-12-19)
- **Severity**: `Low`
- **Component**: `src/config/settings_runtime_hydrator/settings_runtime_hydrator.py`
- **Reported During**: branch code review, 2026-12-19 · **Fix**: [`code_review_fixes_2026-12-19_plan.md`](./docs/plans/code_review_fixes_2026-12-19_plan.md)

#### Observed Behavior
- With one invalid value, a saved gate close threshold of `-55 dB` became `-46 dB`, and the echo canceller in Basic mode kept a step size that its strength setting should replace. Startup, import and the settings API already remove invalid values, so this needed another path.

#### Technical Root Cause
- The fallback applied every value alone and skipped the rules that link values of one batch.

#### Resolution
- Valid values are applied as one batch; single values only if that batch fails too.
- Tests: `tests/test_api/test_settings_param_validation_api.py`.

---

### `KD-029` — Training Audio: Artificial Room Echo Drowns the Voice

- **Status**: `Resolved` (2026-12-19)
- **Severity**: `Medium`
- **Component**: `tools/vad_training/vad_augmenter/vad_augmenter.py`
- **Reported During**: branch code review, 2026-12-19 · **Fix**: [`code_review_fixes_2026-12-19_plan.md`](./docs/plans/code_review_fixes_2026-12-19_plan.md)

#### Observed Behavior
- In the 30 % of training items with room echo, the echo was `20` to `30 dB` louder than the voice, so speech labels pointed at noise. The app is not affected, and no model has been trained yet.

#### Technical Root Cause
- The echo was random noise at the same level as the single voice impulse, but thousands of samples long.

#### Resolution
- The voice is `0` to `15 dB` above the echo (`DRR_MIN_DB`, `DRR_MAX_DB`).
- Tests: `tests/test_tools/test_vad_augmenter.py`.

---

### `KD-030` — Opening a Training Checkpoint Can Run Hidden Code

- **Status**: `Resolved` (2026-12-19)
- **Severity**: `Low`
- **Component**: `tools/vad_training/onnx_exporter/onnx_exporter.py`
- **Reported During**: branch code review, 2026-12-19 · **Fix**: [`code_review_fixes_2026-12-19_plan.md`](./docs/plans/code_review_fixes_2026-12-19_plan.md)

#### Observed Behavior
- A prepared checkpoint file could run any code when it was exported. Training tools only; the app does not use PyTorch.

#### Technical Root Cause
- `torch.load` was called with `weights_only=False`.

#### Resolution
- `weights_only=True`. PyTorch 2.10 or newer is required since `KD-045` (CVE-2026-24747).
- Tests: `tests/test_tools/test_onnx_exporter_parity.py` (training environment).

---

### `KD-031` — Reconnect Can Reopen a Microphone the User No Longer Uses

- **Status**: `Resolved` (2026-12-19)
- **Severity**: `Medium`
- **Component**: `src/audio/input_reconnect_pass/input_reconnect_pass.py`
- **Reported During**: branch code review, 2026-12-19 · **Fix**: [`code_review_fixes_2026-12-19_plan.md`](./docs/plans/code_review_fixes_2026-12-19_plan.md)

#### Observed Behavior
- Microphone A is lost, the user switches to B, and later B is lost or a device change fails: the reconnect watcher waited for A, or recorded from A once it was plugged in again.

#### Technical Root Cause
- The name of the lost microphone was only cleared while the engine was stopped, not while it ran on another microphone.

#### Resolution
- The name is cleared as soon as the watcher sees the engine running.
- Tests: `tests/test_api/test_input_reconnect_pass.py`.

---

### `KD-032` — A Broken Model Passes the Export Check and Replaces the Good One

- **Status**: `Resolved` (2026-12-19)
- **Severity**: `Medium`
- **Component**: `tools/vad_training/onnx_exporter/onnx_exporter.py`
- **Reported During**: branch code review, 2026-12-19 · **Fix**: [`code_review_fixes_2026-12-19_plan.md`](./docs/plans/code_review_fixes_2026-12-19_plan.md)

#### Observed Behavior
- A checkpoint whose outputs are not numbers (NaN) was exported with "parity 0" and overwrote the installed model. Training tools only.

#### Technical Root Cause
- `max(0.0, nan)` is `0.0` in Python, so these differences were ignored.

#### Resolution
- Any difference that is not finite fails the check. The carried-over state is compared as well.
- Tests: `tests/test_tools/test_onnx_exporter_parity.py` (training environment).

---

### `KD-033` — A Timed-Out Command Can Run Beside a New Audio Thread

- **Status**: `Resolved` (2026-12-19)
- **Severity**: `Medium`
- **Component**: `src/audio/worker_command_executor/worker_command_executor.py`
- **Reported During**: branch code review, 2026-12-19 · **Fix**: [`code_review_fixes_2026-12-19_plan.md`](./docs/plans/code_review_fixes_2026-12-19_plan.md)

#### Observed Behavior
- A settings change that timed out during an engine restart could change a node while the new audio thread was already using it.

#### Technical Root Cause
- `m_resolve_timeout` checked for an audio thread before it waited for the lock, but not after.

#### Resolution
- It checks again inside the lock and returns the timeout error if an audio thread is attached.
- Tests: `tests/test_audio/test_ownership_aware_detach.py`.

---

### `KD-034` — Solo Keeps the Old Speech Detector After the Model Download

- **Status**: `Resolved` (2026-12-19)
- **Severity**: `Medium`
- **Component**: `src/dsp_graph/audio_pipeline_service/audio_pipeline_service.py`, `src/dsp_graph/audition_shadow_pool/`
- **Reported During**: branch code review, 2026-12-19 · **Fix**: [`code_review_fixes_2026-12-19_plan.md`](./docs/plans/code_review_fixes_2026-12-19_plan.md)

#### Observed Behavior
- If the speech gate was soloed before the Silero download, solo kept using the simple detector until the app restarted, while the output already used Silero.

#### Technical Root Cause
- The reload after a download skipped the cached solo copies.

#### Resolution
- Cached copies are prepared and reloaded together with the main nodes. Only main nodes decide the reported result.
- Tests: `tests/test_dsp/test_speech_gate_reload.py`.

---

### `KD-035` — Long Debug Captures Lose Their Early Telemetry

- **Status**: `Resolved` (2026-12-19)
- **Severity**: `Low`
- **Component**: `src/diagnostics/diagnostics_constants/diagnostics_constants.py`
- **Reported During**: branch code review, 2026-12-19 · **Fix**: [`code_review_fixes_2026-12-19_plan.md`](./docs/plans/code_review_fixes_2026-12-19_plan.md)

#### Observed Behavior
- The manifest of a 300 s capture held only the last 30 s of telemetry.

#### Technical Root Cause
- The capture limit was raised from 30 to 300 s, but the buffer stayed at 300 packets (10 per second).

#### Resolution
- The buffer size is derived from the capture limit plus 10 s (3,100 packets, about 46 MB, only with `--telemetry`).
- Tests: `tests/test_diagnostics/test_telemetry_trace_recorder.py`.

---

### `KD-036` — Speech Gate Comes Back Open and Replays Old Sound

- **Status**: `Resolved` (2026-12-19)
- **Severity**: `High`
- **Component**: `src/dsp_nodes/speech_gate/speech_gate_node/`, `src/dsp_nodes/speech_gate/speech_decision_engine/`
- **Reported During**: branch code review, 2026-12-19 · **Fix**: [`code_review_fixes_2026-12-19_plan.md`](./docs/plans/code_review_fixes_2026-12-19_plan.md)

#### Observed Behavior
- Switched on again after a bypass, or wired back in, the speech gate let about 220 ms of background noise through and replayed sound from before, with a peak of `0.8` out of silence. After a bypass this came from the first `KD-025` fix; after rewiring it existed before.

#### Technical Root Cause
- Forgetting the decision also restarted the detector warm-up, and the gate stays open during warm-up. The delay line still held old audio.

#### Resolution
- `SpeechDecisionEngine.m_forget_decision` returns to silence without a warm-up. The delay is emptied and the gate starts closed (open in observe mode).
- Tests: `tests/test_dsp/test_speech_gate_hook_state.py`.

---

### `KD-037` — Push-to-Talk Presses Late While the Engine Starts

- **Status**: `Resolved` (2026-12-19)
- **Severity**: `Low`
- **Component**: `src/app/speech_gate_api_wiring/`
- **Reported During**: branch code review, 2026-12-19 · **Fix**: [`code_review_fixes_2026-12-19_plan.md`](./docs/plans/code_review_fixes_2026-12-19_plan.md)

#### Observed Behavior
- If the speaker loopback device opens slowly, speech in that time did not press push-to-talk. Came from the first `KD-026` fix.

#### Technical Root Cause
- The hook hid the speech sources in every state except `RUNNING`, also while starting.

#### Resolution
- The sources are visible while starting and running.
- Tests: `tests/test_api/test_speech_hook_engine_state.py`.

---

### `KD-038` — Two Quick Clicks on Unavailable Detectors Block the Popup

- **Status**: `Resolved` (2026-12-19)
- **Severity**: `Low`
- **Component**: `frontend/webapp/src/workstation/wsPopup.ts`
- **Reported During**: branch code review, 2026-12-19 · **Fix**: [`code_review_fixes_2026-12-19_plan.md`](./docs/plans/code_review_fixes_2026-12-19_plan.md)

#### Observed Behavior
- After clicking two detectors without a model file in quick succession, every edit and Apply in that popup failed.

#### Technical Root Cause
- The second refusal restored the first refused value.

#### Resolution
- The popup goes back to the last accepted value. Toggles are sent one at a time since `KD-048`.
- Tests: checked by script in seven reply orders; `frontend/webapp/tests/nodeSendQueue.test.ts` covers the main ones.

---

### `KD-039` — Speech Gate Refuses All Changes When the Saved Model File Is Gone

- **Status**: `Resolved` (2026-12-19)
- **Severity**: `Medium`
- **Component**: `src/dsp_nodes/speech_gate/speech_gate_node/`, `src/config/settings_runtime_hydrator/`
- **Reported During**: branch code review, 2026-12-19 · **Fix**: [`code_review_fixes_2026-12-19_plan.md`](./docs/plans/code_review_fixes_2026-12-19_plan.md)

#### Observed Behavior
- With ResonantVAD saved and its model file missing, every later change to the speech gate failed, including bypass.

#### Technical Root Cause
- The running node fell back to another detector, but the webapp kept sending the saved choice, which failed the whole batch.

#### Resolution
- New hook `AudioNode.m_restore_parameter`: when settings are loaded, the speech gate keeps the saved choice and runs the fallback. Choosing a missing model that was not in use since then is still refused.
- Tests: `tests/test_dsp/test_speech_gate_reload.py`.

---

### `KD-040` — Training Can Succeed Without Any Speech

- **Status**: `Resolved` (2026-12-19)
- **Severity**: `Medium`
- **Component**: `tools/vad_training/vad_trainer/`, `tools/vad_training/vad_dataset/`
- **Reported During**: branch code review, 2026-12-19 · **Fix**: [`code_review_fixes_2026-12-19_plan.md`](./docs/plans/code_review_fixes_2026-12-19_plan.md)

#### Observed Behavior
- Without the Silero model, all speech clips were skipped. With enough noise and singing clips, training still reported success.

#### Technical Root Cause
- Only the share of skipped items was checked.

#### Resolution
- Training stops before the first epoch if there are no speech clips or the teacher cannot label them, and after an epoch without any speech label.
- Tests: `tests/test_tools/test_vad_trainer.py` (training environment).

---

### `KD-041` — Attribution File Names Only One Author per Source

- **Status**: `Resolved` (2026-12-19)
- **Severity**: `Medium`
- **Component**: `tools/vad_training/dataset_manifest/`
- **Reported During**: branch code review, 2026-12-19 · **Fix**: [`code_review_fixes_2026-12-19_plan.md`](./docs/plans/code_review_fixes_2026-12-19_plan.md)

#### Observed Behavior
- For sources with one author per clip, such as FSD50K, only the first author was credited. CC-BY requires all of them.

#### Technical Root Cause
- One note was kept per source and licence.

#### Resolution
- Every distinct credit gets its own line.
- Tests: `tests/test_tools/test_dataset_manifest.py`.

---

### `KD-042` — Downloading Silero Does Not Help When ResonantVAD Is Missing

- **Status**: `Resolved` (2026-12-19)
- **Severity**: `Low`
- **Component**: `src/dsp_nodes/speech_gate/speech_decision_engine/`
- **Reported During**: branch code review, 2026-12-19 · **Fix**: [`code_review_fixes_2026-12-19_plan.md`](./docs/plans/code_review_fixes_2026-12-19_plan.md)

#### Observed Behavior
- With ResonantVAD chosen and neither model installed, the simple detector kept running after the Silero download, until a restart.

#### Technical Root Cause
- The download only reached speech gates set to Silero, although Silero is the first stand-in for ResonantVAD.

#### Resolution
- A gate whose own detector is missing also takes the downloaded one. The choice stays saved.
- Tests: `tests/test_dsp/test_speech_gate_reload.py`.

---

### `KD-043` — Saved Detector Name in Other Letter Case Leaves Mixed Settings

- **Status**: `Resolved` (2026-12-19)
- **Severity**: `Low`
- **Component**: `src/dsp_nodes/speech_gate/speech_gate_node/`
- **Reported During**: branch code review, 2026-12-19 · **Fix**: [`code_review_fixes_2026-12-19_plan.md`](./docs/plans/code_review_fixes_2026-12-19_plan.md)

#### Observed Behavior
- A settings file with `Resonant_CNN` and no model file: the node showed one detector and was configured for another. Came from the `KD-039` fix.

#### Technical Root Cause
- The name was checked without regard to case but stored as written.

#### Resolution
- The checked, normalized name is stored.
- Tests: `tests/test_dsp/test_speech_gate_reload.py`.

---

### `KD-044` — Pauses in Singing Clips Are Labelled as Singing

- **Status**: `Resolved` (2026-12-19)
- **Severity**: `Medium`
- **Component**: `tools/vad_training/vad_dataset/`
- **Reported During**: branch code review, 2026-12-19 · **Fix**: [`code_review_fixes_2026-12-19_plan.md`](./docs/plans/code_review_fixes_2026-12-19_plan.md)

#### Observed Behavior
- Room noise in a pause was labelled as singing in every frame, so the detector would learn to open on noise.

#### Technical Root Cause
- Every frame above -80 dBFS counted as singing.

#### Resolution
- Silence is judged against the whole clip: 35 dB below its loudest frame, or just above its noise floor in noisier clips (at most 20 dB below the loudest frame). Clips with less than about 20 dB between singing and noise can still get wrong labels.
- Tests: `tests/test_tools/test_vad_dataset.py`.

---

### `KD-045` — Training Requirements Allow PyTorch Versions That Cannot Export

- **Status**: `Resolved` (2026-12-19)
- **Severity**: `Low`
- **Component**: `requirements-training.txt`
- **Reported During**: branch code review, 2026-12-19 · **Fix**: [`code_review_fixes_2026-12-19_plan.md`](./docs/plans/code_review_fixes_2026-12-19_plan.md)

#### Observed Behavior
- PyTorch 2.3 and 2.4 met the requirements, but the export failed after the training.

#### Technical Root Cause
- The export uses two arguments; 2.5 is the first version with both.

#### Resolution
- Minimum is now 2.10, which also closes the checkpoint hole CVE-2026-24747 (`KD-030`).
- Tests: function signatures of 2.4, 2.5 and 2.6 compared in the PyTorch source; the training environment has 2.16.

---

### `KD-046` — Cancel Cannot Return to a Saved Detector Without Its Model

- **Status**: `Resolved` (2026-12-19)
- **Severity**: `Medium`
- **Component**: `src/dsp_nodes/speech_gate/speech_decision_engine/`
- **Reported During**: branch code review, 2026-12-19 · **Fix**: [`code_review_fixes_2026-12-19_plan.md`](./docs/plans/code_review_fixes_2026-12-19_plan.md)

#### Observed Behavior
- With ResonantVAD saved and its model file missing: preview another detector and press Cancel. The speech gate then refused every change, as in `KD-039`.

#### Technical Root Cause
- The saved choice was only accepted while it was unchanged. Cancel and the rollback after a refused change set it again.

#### Resolution
- The gate remembers the saved choice and accepts it until the settings are loaded again. Extended to every detector in use by `KD-050`.
- Tests: `tests/test_dsp/test_speech_gate_reload.py`.

---

### `KD-047` — Audio Restarts on the Old Microphone After a Settings Import

- **Status**: `Resolved` (2026-12-19)
- **Severity**: `Medium`
- **Component**: `src/audio/audio_engine_service/`, `src/audio/input_reconnect_pass/`
- **Reported During**: branch code review, 2026-12-19 · **Fix**: [`code_review_fixes_2026-12-19_plan.md`](./docs/plans/code_review_fixes_2026-12-19_plan.md)

#### Observed Behavior
- Settings with another microphone were loaded while the audio thread was stuck. Audio came back on the old microphone, while the settings and the UI showed the new one. Came from the `KD-027` fix.

#### Technical Root Cause
- The automatic restart used the engine's old configuration.

#### Resolution
- `m_reconfigure(..., is_saved=True)`: settings that are already saved are kept for the restart. A change that was refused and not saved still goes back to the old microphone. The reconnect pass notices when another microphone was saved while it waits.
- Tests: `tests/test_api/test_input_reconnect_pass.py`.

---

### `KD-048` — A Refused Toggle Also Undoes the Next One

- **Status**: `Resolved` (2026-12-19)
- **Severity**: `Low`
- **Component**: `frontend/webapp/src/workstation/wsPopup.ts`
- **Reported During**: branch code review, 2026-12-19 · **Fix**: [`code_review_fixes_2026-12-19_plan.md`](./docs/plans/code_review_fixes_2026-12-19_plan.md)

#### Observed Behavior
- Clicking an unavailable detector and then, before the reply, a valid option: both were undone. OK in that moment saved the refused value.

#### Technical Root Cause
- Every request carries the whole popup state, so the second one contained the refused value too.

#### Resolution
- Toggles are sent one at a time without the values still waiting. A refusal undoes only its own toggle, slider changes made meanwhile are sent again, and OK waits for open replies.
- Tests: checked by script in eleven click orders; `frontend/webapp/tests/nodeSendQueue.test.ts` covers the main ones.

---

### `KD-049` — Heartbeat Test Fails at Random

- **Status**: `Resolved` (2026-12-19)
- **Severity**: `Low`
- **Component**: `tests/test_api/test_m13_vad_hook_api.py`
- **Reported During**: branch code review, 2026-12-19 · **Fix**: [`code_review_fixes_2026-12-19_plan.md`](./docs/plans/code_review_fixes_2026-12-19_plan.md)

#### Observed Behavior
- The test failed in about half of the runs.

#### Technical Root Cause
- It ended on a key press that releases itself after 500 ms. That restarted the heartbeat timer, so the heartbeat was due exactly when the test looked.

#### Resolution
- The test ends on a release and waits for the heartbeat for up to 5 s.
- Tests: six runs in a row passed.

---

### `KD-050` — Cancel Cannot Return to Silero When It Is Not Downloaded

- **Status**: `Resolved` (2026-12-19)
- **Severity**: `High`
- **Component**: `src/dsp_nodes/speech_gate/speech_decision_engine/`
- **Reported During**: branch code review, 2026-12-19 · **Fix**: [`code_review_fixes_2026-12-19_plan.md`](./docs/plans/code_review_fixes_2026-12-19_plan.md)

#### Observed Behavior
- Fresh install without the Silero model: click Heuristic, then Cancel. The speech gate refused every later change, including bypass.

#### Technical Root Cause
- The `KD-046` fix only remembered a detector that had failed to load from the settings. The default Silero never goes that way.

#### Resolution
- The gate accepts every detector that was configured since the settings were loaded, with its fallback. Silero is the default, so it can always be chosen; the popup shows which detector runs. Its notice no longer blames Silero when ResonantVAD is the missing one.
- Tests: `tests/test_dsp/test_speech_gate_reload.py`; 4957 random checks over previews, rollbacks, reloads and solo copies without a refused earlier state.

---

### `KD-051` — A Late Cancel Overwrites a Newer Edit

- **Status**: `Resolved` (2026-12-19)
- **Severity**: `Medium`
- **Component**: `frontend/webapp/src/workstation/wsSync.ts`, `wsPopup.ts`
- **Reported During**: branch code review, 2026-12-19 · **Fix**: [`code_review_fixes_2026-12-19_plan.md`](./docs/plans/code_review_fixes_2026-12-19_plan.md)

#### Observed Behavior
- Click a slow toggle, press Cancel, reopen the same node, change something and press OK: the live node could end on the old values while the UI showed the new ones. Came from the `KD-048` fix.

#### Technical Root Cause
- Cancel sent the old state only after open replies, and nothing ordered it against later requests.

#### Resolution
- All updates of one node go out one after another in the order they were made, with the state of that moment. Waiting slider previews are replaced by the newest one.
- Tests: checked by script (slow toggle, Cancel and newer edit; other nodes are not held up; slider previews; refused requests and network errors). In the repository: `frontend/webapp/tests/nodeSendQueue.test.ts` (order of saves, other nodes, no answer) and `frontend/webapp/tests/nodeDialogReplaced.test.ts` (cancel of a waiting preview).

---

### `KD-052` — Forced Push-to-Talk Release Still Says ACTIVE

- **Status**: `Resolved` (2026-12-19)
- **Severity**: `Medium`
- **Component**: `src/dsp_nodes/speech_gate/vad_edge_publisher/`
- **Reported During**: branch code review, 2026-12-19 · **Fix**: [`code_review_fixes_2026-12-19_plan.md`](./docs/plans/code_review_fixes_2026-12-19_plan.md)

#### Observed Behavior
- After a bypass, stop or fault while speaking, the hook sent `active: false` together with `state: ACTIVE` and the last probability. New clients and `/api/hooks/vad/status` got the same.

#### Technical Root Cause
- A forced release only changed `active`.

#### Resolution
- It now also reports `SILENT` and probability 0, as the broadcaster already did for nodes that vanish.
- Tests: `tests/test_dsp/test_speech_gate_hook_state.py`.

---

### `KD-053` — Benchmark Shows Noise Scores Without Noise

- **Status**: `Resolved` (2026-12-19)
- **Severity**: `Medium`
- **Component**: `tools/vad_training/vad_benchmark/`, `tools/vad_training/vad_dataset/`
- **Reported During**: branch code review, 2026-12-19 · **Fix**: [`code_review_fixes_2026-12-19_plan.md`](./docs/plans/code_review_fixes_2026-12-19_plan.md)

#### Observed Behavior
- If the test set had no usable noise clip, the report listed clean-audio scores as results from -5 to 20 dB SNR.

#### Technical Root Cause
- Without a noise clip the audio was left clean, also when a fixed SNR was asked for.

#### Resolution
- At a fixed SNR, clips without usable noise are left out. Without any, the SNR rows are missing and the tool says so.
- Tests: `tests/test_tools/test_vad_benchmark.py`: no noise clips, unreadable, silent and usable ones.

---

### `KD-054` — Reconnecting Push-to-Talk Client Can Keep the Wrong Key State

- **Status**: `Resolved` (2026-12-19)
- **Severity**: `Medium`
- **Component**: `src/api/vad_hook_broadcaster_service/`
- **Reported During**: branch code review, 2026-12-19 · **Fix**: [`code_review_fixes_2026-12-19_plan.md`](./docs/plans/code_review_fixes_2026-12-19_plan.md)

#### Observed Behavior
- A client that reconnected after a forced release could get a snapshot with a lower number than events it had already seen, and drop it as old. A node that had vanished was missing, so a key released while the client was offline could stay pressed.

#### Technical Root Cause
- The snapshot used the node's own counter, the live events the hook's counter. Only nodes that were present were listed.

#### Resolution
- The snapshot carries the last number sent per node and lists released nodes as inactive.
- Tests: `tests/test_api/test_vad_hook_broadcaster_service.py`.

---

### `KD-055` — Failed Validation Counts as No Validation Data

- **Status**: `Resolved` (2026-12-19)
- **Severity**: `Medium`
- **Component**: `tools/vad_training/vad_trainer/`
- **Reported During**: branch code review, 2026-12-19 · **Fix**: [`code_review_fixes_2026-12-19_plan.md`](./docs/plans/code_review_fixes_2026-12-19_plan.md)

#### Observed Behavior
- If validation failed, for example without free GPU memory, the checkpoint was chosen by training loss and the message said the validation split was empty.

#### Technical Root Cause
- Every error became `NaN`, which also stood for an empty split. A batch that failed to load was skipped without being counted.

#### Resolution
- Errors stop the training with their reason. The training loss is used only when the split really is empty; an epoch whose validation loss is not finite is not saved.
- Tests: `tests/test_tools/test_vad_trainer.py` (training environment).

---

### `KD-056` — 8-bit WAV Clips Load With a Large Offset

- **Status**: `Resolved` (2026-12-19)
- **Severity**: `Low`
- **Component**: `tools/vad_training/vad_dataset/`
- **Reported During**: branch code review, 2026-12-19 · **Fix**: [`code_review_fixes_2026-12-19_plan.md`](./docs/plans/code_review_fixes_2026-12-19_plan.md)

#### Observed Behavior
- Without the `soundfile` package, silence in an 8-bit WAV was read as a constant value of 0.5, so pauses counted as loud.

#### Technical Root Cause
- 8-bit WAV stores silence as 128. The loader only divided by 255.

#### Resolution
- The middle value is subtracted first.
- Tests: `tests/test_tools/test_vad_dataset.py`: 8, 16 and 32 bit, silence and tone.

---

### `KD-057` — Detect Only Does Not Take Effect on a Closed Speech Gate

- **Status**: `Resolved` (2026-12-19)
- **Severity**: `High`
- **Component**: `src/dsp_nodes/speech_gate/speech_gate_node/`
- **Reported During**: branch code review, 2026-12-19 · **Fix**: [`code_review_fixes_2026-12-19_plan.md`](./docs/plans/code_review_fixes_2026-12-19_plan.md)

#### Observed Behavior
- Choosing `observe` (Detect Only) while the gate was closed, in silence or bypassed, left the audio delayed by the lookahead while the node reported no delay. Switching while speaking could click: a step of up to 0.37 with 4096-sample blocks.

#### Technical Root Cause
- The new mode waited for a closed gate at the end of a block, but observe mode opens the gate in every block. While fading, the mode changed inside the block that still faded out, and the block that finished the fade-in was copied without its ramp.

#### Resolution
- The mode changes at the start of a block when the gate is closed, and a block is only copied when it has no ramp.
- Tests: `tests/test_dsp/test_speech_gate_hook_state.py`: closed by bypass and by silence, switching while speaking with blocks of 128 and 4096.

---

### `KD-058` — OK Can Save an Option Clicked While It Waits

- **Status**: `Resolved` (2026-12-19)
- **Severity**: `Low`
- **Component**: `frontend/webapp/src/workstation/wsPopup.ts`
- **Reported During**: branch code review, 2026-12-19 · **Fix**: [`code_review_fixes_2026-12-19_plan.md`](./docs/plans/code_review_fixes_2026-12-19_plan.md)

#### Observed Behavior
- Click an option, press OK, then click another option before the first reply: OK saved the second one although the backend had not accepted it yet.

#### Technical Root Cause
- OK waited only for the options clicked before it.

#### Resolution
- OK waits until no option is open.
- Tests: checked by script together with the eleven cases of `KD-048`; `frontend/webapp/tests/nodeSendQueue.test.ts` clicks a switch after OK.

---

### `KD-059` — Benchmark Can Mix in Silence as Noise

- **Status**: `Resolved` (2026-12-19)
- **Severity**: `Medium`
- **Component**: `tools/vad_training/vad_augmenter/`
- **Reported During**: branch code review, 2026-12-19 · **Fix**: [`code_review_fixes_2026-12-19_plan.md`](./docs/plans/code_review_fixes_2026-12-19_plan.md)

#### Observed Behavior
- A noise clip with long pauses often added nothing, yet the item counted as a result at that SNR: 138 of 200 draws from a clip with one second of sound in ten.

#### Technical Root Cause
- Only the whole clip was checked for sound, but a random excerpt is mixed in.

#### Resolution
- Silent excerpts are drawn again; as a last resort the excerpt starts at the loudest sample. Clips that never exceed -60 dBFS are not used.
- Tests: `tests/test_tools/test_vad_augmenter.py`: 200 draws, every one within 0.1 dB of the requested SNR.

---

### `KD-060` — Capture Reports `DONE` Before Its Log Entry Exists

- **Status**: `Resolved` (2026-12-20)
- **Severity**: `Low`
- **Component**: `src/diagnostics/debug_sample_capture_service/`
- **Reported During**: GitHub Actions, `test (windows-latest, py3.12)`, run 50662921543, 2026-12-20 (the log is `.venv/temp/fail-windows.txt`)

#### Observed Behavior
- `test_log_excerpt_includes_preroll_and_completion_is_logged` failed on the Windows runner only: `assert 'capture DONE: <id>' in ''`. The other 1231 tests passed. It passes locally and on faster machines.

#### Technical Root Cause
- `__m_finish` published the final state (`DONE`/`FAILED`) first, then wrote the manifest, ran the retention policy and only then buffered the "capture DONE" runtime-log entry.
- Anything that polls the state (the test, an API client) and then flushes the log can run in that gap and find no entry. The slower Windows runner (file writes, `fsync`) widens the gap.

#### Resolution
- The log entry is written before the final state is published (also on the failure path), so `DONE`/`FAILED` means everything is recorded.
- Tests: the existing `test_debug_sample_capture_service.py` test now holds. Docs deck CFG `173.json` regenerated.

---

### `KD-062` — Wires Miss Their Sockets After a Card Changes Side

- **Status**: `Resolved` (2026-12-22)
- **Severity**: `Low`
- **Component**: `frontend/webapp/src/styles/ws-1-shell-canvas-nodes.styl`
- **Reported During**: M16, move of AI Denoise behind the speech gate, 2026-12-22

#### Observed Behavior
- After loading the page or adding a node, a wire could end up to 60 px beside its socket until a card was moved.

#### Technical Root Cause
- Sockets slid to their new edge in 0.2 s, but the wires were measured once, at the start of the slide.

#### Resolution
- Sockets jump to their edge. Only their colour and glow are animated.
- Tests: checked with screenshots of a fresh full chain and after **+ Add Filter**.

---

### `KD-065` — Speech Detection Stays Off After an Audio Restart

- **Status**: `Resolved` (2026-12-22)
- **Severity**: `Medium` (rare: the detector must be busy for more than 2 seconds while audio stops)
- **Component**: `src/dsp_nodes/speech_gate/vad_inference_worker/`
- **Reported During**: review of the M16 code for reusable parts, 2026-12-22

#### Observed Behavior
- When the detector thread was too busy to stop in time, the next start reported success, but no new decisions arrived.

#### Technical Root Cause
- The start saw the old thread still running and did nothing, while the stop request stayed set. The thread then left. AI Denoise had the same fault in its own copy of the code.

#### Resolution
- Both workers use `WorkerThread` (`src/common`). A start takes back the stop request, or waits for a thread that is already leaving and starts a new one.
- Tests: `tests/test_common/test_worker_thread.py`, `tests/test_dsp/test_speech_gate_lifecycle.py`.

----

---

### `KD-066` — A Background Service Can Run Twice After a Restart

- **Status**: `Resolved` (2026-12-22)
- **Severity**: `Low` (rare: the service must be busy for longer than its stop time, 1 second in most, when it is stopped)
- **Component**: `src/api/telemetry_stream_service/`, `src/api/vad_hook_broadcaster_service/`, `src/diagnostics/` (`EngineStatusProbe`, `DebugSampleCaptureService`, `TelemetryTraceRecorder`)
- **Reported During**: review of the M16 code for reusable parts, 2026-12-22

#### Observed Behavior
- After a stop that timed out, the next start left two threads doing the same work. Reproduced with the live meters: two publishers sent every packet.

#### Technical Root Cause
- The stop forgot the thread even when it had not ended. The start cleared the shared stop request, which revived the old thread, and started a second one.

#### Resolution
- All five use `WorkerThread` (`src/common`), and so does `ReconnectSupervisor`, which had its own correct version. Test: `test_restart_while_the_publisher_is_busy_keeps_one_thread`.

---

### `KD-075` — Windows 11 May Slow the App's Timers While Its Window Is Hidden

- **Status**: `Resolved` (2026-12-29, automated tests; that Windows did this to the app was never confirmed)
- **Severity**: `High`
- **Component**: process start (`src/app/application_launcher/`), `src/win32/`, `run.ps1` (`Start-Process` of the server)
- **Reported During**: diagnosis of `KD-068`, 2026-12-28

#### Observed Behavior
- Heard: single clicks without any load, as soon as a game fills the screen.
- Trigger: Windows ignores the 1 ms timer request of a program whose window is hidden and that it takes for silent. `run.ps1` starts the app hidden.
- Measured in the bench with Windows' own switch for this behaviour: `4` device holes in 45 s without load and `12` with light Python work, against `0` and `0` with working timers; `171` against `9` with a 20 ms Python job every 200 ms. The 5 ms wait of PortAudio becomes 15.5 ms, and handing over the interpreter lock takes 14 – 20 ms instead of 6 ms.
- Against it: Windows does this only to programs that are also silent, and this one plays sound. Still, another real-time audio program had this problem in full-screen games and was cured by the switch.

#### Technical Root Cause
- The app never tells Windows to keep its timers (`SetProcessInformation`, `ProcessPowerThrottling`); no call in `src/`.

#### Resolution
- At the start `RealTimePreparer` (`src/app`) forbids Windows both measures, ignoring the timer request and slowing the processor (`ProcessPowerThrottling`, `src/win32`). No delay. Windows 10 knows only the second one and never does the first.
- When Windows refuses, the app runs on and its log says so, also without `--dev`.
- Tests: `tests/test_win32/test_windows_calls.py`, `tests/test_app/test_real_time_preparer.py`, `tests/test_app/test_main_entry_point.py`.

---

### `KD-077` — A Failed Block in a Node Is Replaced by the Raw Input Without a Fade or the Right Delay

- **Status**: `Resolved` (2026-12-29; no failure was ever seen in a log, so the clicks of `KD-068` have other causes)
- **Severity**: `Medium`
- **Component**: `src/dsp_core/audio_node/audio_node.py` (`m_process`, `m_contain_fault`)
- **Reported During**: sweep for `KD-068`, 2026-12-28

#### Observed Behavior
- Heard: a click at both ends of one 21 ms block, with older or newer sound in between.
- Trigger: any exception inside a node.
- Measured with forced failures and a loud 40 + 150 Hz tone: steps of `-18` to `+3 dBFS` between two samples.

#### Technical Root Cause
- `m_fault_fallback` got the input as it was. In a node with a delay that is a jump in time, and nothing blended it.

#### Resolution
- `FaultCoverCrossfader` (`src/dsp_math`) stores the input of every node that blends its bypass. A failed block is the input at the node's own delay; the step to it decays in 10 ms, and the node comes back like after a bypass. The largest step is now `-41 dBFS`.
- A node that stays broken keeps its delay, so the delay of the chain does not change. The output keeps its cap.
- Left as it was: the speech gate, which has its own delayed fault output. If it fails while it is shut, "fail open" lets the sound in at once.
- An exception outside the nodes still drops the whole block: see `KD-070`.
- Tests: `tests/test_dsp/test_fault_cover.py`, `tests/test_dsp_math/test_fault_cover_crossfader.py`.

---

### `KD-070` — One Block Later Than About 15 ms Empties the Output Buffer, With Hard Edges

- **Status**: `Resolved` (2026-12-29, automated tests; the check on a real call is in `BACKLOG.md`)
- **Severity**: `Critical` (seen in real logs of this machine)
- **Component**: `src/audio/drift_corrected_output_feed/drift_corrected_output_feed.py` (`m_audio_callback`, `s_TargetFill`), `src/audio/master_output_constants/master_output_constants.py`
- **Reported During**: diagnosis of `KD-068`, 2026-12-28

#### Observed Behavior
- Heard: a click, 5 – 50 ms of silence, a click; several in a row look like a burst.
- Trigger: any single block more than about 15 ms late: processor load, a pure-Python job of 20 ms on another thread, a slow model.
- Measured, real logs of December on this machine (buffer `256`): `318` empty rings in 74 min, `274` of them beside a missed DSP deadline.
- Measured, simulation at buffer `1024`: a block 15 ms late empties the ring in `9 %` of cases, 20 ms in `42 %`, 25 ms in `93 %`. With 20 ms more fill: 30 ms late `0 %`, 40 ms `48 %`. Bench: a 20 ms Python job every 200 ms gives `17` empty rings in 45 s on an otherwise idle machine.

#### Technical Root Cause
- `TARGET_FILL_MS` was 20 ms and `s_TargetFill` returns the larger of that and one block, so about one block was in reserve.
- On a short read the callback played what was left and filled up with zeros, then stayed silent until the ring was full to the start level again. The sound stopped and started in the middle of the waveform, without a fade.

#### Resolution
- `TARGET_FILL_MS` is 40 ms instead of 20 (approved by the maintainer), so the queue holds 40 ms or one block, whichever is longer. Costs 20 ms of delay up to buffer `512` (48 kHz), 19 ms at `1024`, nothing from `2048` on; **Total delay** includes it. Test: `tests/test_audio/test_output_reserve.py`. Simulated, how often one late block empties the ring:

  | Buffer | Reserve | 20 ms late | 30 ms late | 40 ms late |
  | ---: | :--- | ---: | ---: | ---: |
  | `256` | before / now | `50 %` / `0 %` | `66 %` / `0 %` | `100 %` / `0 %` |
  | `512` | before / now | `41 %` / `0 %` | `100 %` / `0 %` | `100 %` / `41 %` |
  | `1024` | before / now | `50 %` / `0 %` | `100 %` / `0 %` | `100 %` / `50 %` |
  | `2048` | the same | `0 %` | `41 %` | `100 %` |

- An empty ring gives a soft dip instead of two clicks, at no extra delay: `OutputCutFader` lets the sound fade out over 5 ms (the last samples played backwards, because nothing else is left to play) and fades it in over 5 ms when it returns. Measured with a 440 Hz tone at level `0.5` in 12 simulated stalls: the largest step from sample to sample was `0.50` and is `0.029` now, as in the tone itself. Test: `tests/test_audio/test_output_cuts.py`.

---

### `KD-071` — The Windows Output Buffer Holds Only 20 ms and Its Holes Are Never Counted

- **Status**: `Resolved` (2026-12-29, automated tests; the check on a real call is in `BACKLOG.md`)
- **Severity**: `Critical` (most holes measured after today's fixes are of this kind, and the app showed none of them)
- **Component**: `src/audio/sound_device_stream_factory/sound_device_stream_factory.py`, `src/audio/master_output_constants/master_output_constants.py` (`LATENCY_HINT`), `src/audio/drift_corrected_output_feed/drift_corrected_output_feed.py` (`m_audio_callback`)
- **Reported During**: diagnosis of `KD-068`, 2026-12-28

#### Observed Behavior
- Heard: clicks with 10 ms holes, while "dropouts" in the app stayed at 0 (until 2026-12-29).
- Trigger: the Python output callback comes more than about 15 ms late.
- Measured, simulation of PortAudio's shared-mode loop: no hole up to 15 ms late, `30 %` at 18 ms, always at 25 ms. Bench, new build under load: `171` device holes against `3` counted empty rings. With a device buffer of 50 ms and 40 ms more ring fill: `0` holes although the callback was more than 15 ms late `43` times.

#### Technical Root Cause
- `LATENCY_HINT` was `"low"` for every sound system, which gives a 20 ms buffer in shared mode. PortAudio refills it by polling every 5 ms, and the callback must get the interpreter lock in time.
- When the buffer runs dry Windows plays silence. PortAudio never sets its underflow flag in WASAPI shared mode, and the callback ignores `status` anyway.

#### Resolution
- A hole is counted when two callbacks are further apart than the device buffer (the delay PortAudio reports for the open stream) while sound was playing. It is `device_holes` in the output status, part of "dropouts" on the page, and the log names it. A device that reports no delay is not judged. Test: `tests/test_audio/test_output_device_holes.py`.
- Windows is asked for 50 ms (`WASAPI_LATENCY_S`; approved by the maintainer) instead of 20. Other sound systems keep the buffer they had. Costs 30 ms of delay for the voice and the headphone monitor; **Total delay** includes it, because it adds what PortAudio reports. Simulated shared mode: a gap of 30 ms left a hole in every case with 20 ms, a gap of 45 ms leaves none with 50 ms. Test: `tests/test_audio/test_output_device_buffer.py`.
- Not done: a C callback that needs no interpreter lock. The structure for it is `KD-079`.

---

## Defect Log Template

```markdown
### `KD-XXX` — Short Descriptive Title

- **Status**: `Open | In Progress | Deferred | Resolved`
- **Severity**: `Low | Medium | High | Critical`
- **Component**: `module/path.py`
- **Reported During**: `Milestone / Test Case / Date`

#### Observed Behavior
...

#### Technical Root-Cause Hypotheses
...

#### Workaround
...

#### Planned Resolution Path
...
```

---

## Cross-References

- [`POC_DEVELOPMENT_PLAN.md`](./POC_DEVELOPMENT_PLAN.md)
- [`MANUAL_TESTING_PLAN.md`](./MANUAL_TESTING_PLAN.md)
- [`docs/reviews/m09_io_and_aec_review_notes.md`](./docs/reviews/m09_io_and_aec_review_notes.md)
- [`docs/plans/_legacy/m09_io_and_aec_plan.html`](./docs/plans/_legacy/m09_io_and_aec_plan.html)
- [`docs/plans/_legacy/m11_1_idle_room_fix_plan.html`](./docs/plans/_legacy/m11_1_idle_room_fix_plan.html)
- [`docs/plans/_legacy/m11_2_loopback_aec_fix_plan.html`](./docs/plans/_legacy/m11_2_loopback_aec_fix_plan.html)
- [`docs/dsp_research/acoustic_echo_cancellation.md`](./docs/dsp_research/acoustic_echo_cancellation.md)
- [`docs/dsp_research/loopback_clock_sync.md`](./docs/dsp_research/loopback_clock_sync.md)
- [`docs/dsp_research/aec_delay_estimation.md`](./docs/dsp_research/aec_delay_estimation.md)
