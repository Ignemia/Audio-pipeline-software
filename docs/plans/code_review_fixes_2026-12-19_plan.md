# Code Review Fix Loop (2026-12-19): Plan, Evidence and Result

Review of the `experimental` branch, repeated until no finding is left. Each round: review, reproduce and research, plan, fix, full test gate. This document is the plan and the log.

**Status**: rounds 1 to 9 implemented, all gates green. Round 9 was the last one, by decision of the maintainer; it still had findings, so this is not a clean review.

## Round 1

### 1. Findings

| # | Defect | What goes wrong | Severity |
| :- | :- | :--- | :- |
| R1 | `KD-025` | Switching a bypassed speech gate back on presses push-to-talk again, although nobody speaks | important |
| R2 | `KD-026` | Push-to-talk stays pressed after an engine stop if the audio thread is stuck in a block | important |
| R3 | `KD-027` | Changing the microphone while the audio thread is stuck leaves audio off, also after a retry | important |
| R4 | `KD-028` | One bad saved value changes other, valid values of the same node | minor |
| R5 | `KD-029` | Training data: the artificial room echo is far louder than the voice | important |
| R6 | `KD-030` | A training checkpoint file can run hidden code when it is opened | minor, security |
| F3 | `KD-022` | High-pass presets keep the old Q (open since the [M10 review](../reviews/m10_code_review_2026-12-19.md)) | important |
| C1, C2, D1, D2, D5 | none | M10 review leftovers: ignored return values, unused constants, wrong help texts, wrong plan entries | minor |
| Tests | none | M10 tests skipped instead of failing when a class disappears; the sample-rate test never changed the rate | minor |

R4 was reported as important. Reproducing it showed that it needs a saved file whose keys are in an unusual order, or a node in Basic mode whose linked values disagree. Startup, import and the settings API already remove bad values first. It is therefore rated minor.

### 2. Research

| Finding | Evidence | Conclusion |
| :- | :--- | :--- |
| R1 | Reproduced: first silent block after the bypass published `active=true` | The decision logic kept its last state. Unwiring a node already forgets it (`m_release_vad`), so bypass uses the same call |
| R2, R3 | Reproduced with an audio thread held inside its first block | The stop path returned before the only step that releases the key, and the engine forgot that it had been running |
| R4 | Gate: close threshold -55 became -46 dB. AEC in Basic mode: step size 0.1 instead of the derived 0.505 | Rules that link several values only work when the values are applied as one batch |
| R5 | Reproduced: voice-to-echo ratio -20 to -30 dB over 50 random rooms. The ACE corpus of seven measured rooms groups its recordings into below 2, 2 to 5 and above 5 dB ([Eaton et al., 2016](https://arxiv.org/pdf/1606.03365), Fig. 9). [PoCoNet](https://arxiv.org/pdf/2008.04470) also treats the direct sound separately and scales it to 1 | Draw the ratio from 0 to 15 dB. The upper end is a project choice for close microphones; no source gives a range for voice detection |
| R6 | A test file created a directory while being opened. PyTorch made the restricted loader (`weights_only=True`) its default in 2.6 ([announcement](https://dev-discuss.pytorch.org/t/bc-breaking-change-torch-load-is-being-flipped-to-use-weights-only-true-by-default-in-the-nightlies-after-137602/2573)); it had its own hole before 2.10 ([CVE-2026-24747](https://nvd.nist.gov/vuln/detail/CVE-2026-24747)). The training environment has 2.16 | Use the restricted loader. Our checkpoints hold only weights, numbers and lists, so nothing else changes |
| F3 | [`hpf_preset_q_completeness.md`](../dsp_research/hpf_preset_q_completeness.md) | Option A of that dossier, plus a slider step that selects 0.707 |

### 3. Plan and what was built

| Step | Change | Files |
| :- | :--- | :--- |
| 1 | High-pass: a failed slope change keeps the old slope and is reported. Unused constant removed | `high_pass_slope_crossfader.py`, `smoothed_high_pass_cascade.py` |
| 2 | High-pass node: failures of the filter are returned as errors instead of success; presets set Q to 0.707; unused constants removed | `src/dsp_nodes/highpass/` |
| 3 | Speech gate: on the first bypassed block, forget the decision and release the key | `speech_gate_node.py` |
| 4 | `WorkerCommandExecutor.m_post(command) -> bool`: queue without waiting. The engine uses it to stop the node workers as soon as a stuck audio thread ends, on that thread, so node state still has one writer | `worker_command_executor.py`, `audio_engine_service/utils.py` |
| 5 | Push-to-talk hook: while a stopping audio thread still owns the nodes, the hook sees no speech source and releases the key at once | `speech_gate_api_wiring.py` (`s_GetLiveSources`, `s_BuildHook`), `application_launcher.py` |
| 6 | A reconfigure that hits a stuck thread leaves the engine in `INPUT_LOST`, not `ERROR`. A retry restarts audio, and the reconnect watcher also does so by itself. A stop by the user cancels this | `audio_engine_service.py` |
| 7 | Saved settings: drop bad values, apply the rest as one batch; single values only if the batch fails too | `settings_runtime_hydrator.py` |
| 8 | Training: echo at 0 to 15 dB below the voice; restricted checkpoint loading | `vad_augmenter.py`, `onnx_exporter.py` |
| 9 | Webapp: Q in 3 filter presets and 6 pipeline presets, slider step, slope help text and labels, neutral wording of the microphone message | `frontend/webapp/src/` |
| 10 | Tests: M10 loader fails instead of skipping; sample-rate test changes the rate | `tests/` |

**Options not taken**
- R2, releasing the key directly from the stopping thread: two threads would write to the same event queue.
- R3, a separate "restart owed" flag: audio would stay off until the user tries again. `INPUT_LOST` already means "audio should run, keep trying".

**Side effects**
- `INPUT_LOST` now also covers a stuck audio thread, so the message reads "Microphone stream stopped. Reconnecting…" instead of "Microphone disconnected".
- While the audio thread is stuck, a newly connected push-to-talk client gets an empty list of nodes.
- Picking a high-pass preset replaces a custom Q.
- Training runs with the same seed give different audio than before. No model has been trained yet.

### 4. Evidence

Each behaviour test below failed on the old code and passes now.

| Finding | Test |
| :- | :--- |
| R1 | `test_speech_gate_hook_state.py`: silence after a bypass stays released; new speech still presses |
| R2 | `test_engine_stale_worker_handoff.py`: key released while the thread is stuck; node workers stopped when it ends. `test_ownership_aware_detach.py`: `m_post` |
| R3 | `test_engine_stale_worker_handoff.py`: retry restarts audio; a user stop stays stopped |
| R4 | `test_settings_param_validation_api.py`: same result with and without the bad value, for gate and AEC |
| R5 | `test_vad_augmenter.py`: ratio within 0 to 15 dB for 50 random rooms |
| R6 | `test_onnx_exporter_parity.py`: hidden code is refused (training environment only) |
| F3, C1 | `test_highpass_review.py`: T-REV-06 (no longer an expected failure), T-REV-07, T-REV-10, T-REV-11 |

**Full gate**: 1142 passed, 4 skipped (PyTorch tests; they pass in the training environment, 43 of 43), no expected failures left. Ruff, Pyrefly, docs drift and frontend checks clean. Golden vectors unchanged.

### 5. Not changed

- `KD-023` (hard bypass switch on three nodes) and `KD-024` (old sound after rewiring): known, low severity, left out of Task 10-002 on purpose. The review did not report them. `KD-025` removes the push-to-talk obstacle named in `KD-023`.
- The listening checks in [`MANUAL_TESTING_PLAN.md`](../../MANUAL_TESTING_PLAN.md) Test Case 18 are for the maintainer.

## Round 2

### 1. Findings

| # | Defect | What goes wrong | Severity |
| :- | :- | :--- | :- |
| R7 | `KD-031` | After a switch from microphone A to B, a later loss waits for A, or records from A | important |
| R8 | `KD-032` | A model that outputs NaN passes the export check and replaces the good one | important |
| R9 | `KD-033` | A command that timed out can change a node while a new audio thread uses it | important |
| R10 | `KD-034` | Solo of the speech gate keeps the old detector after the model download | important |
| R11 | `KD-035` | A 300 s debug capture has telemetry for its last 30 s only | important |

All five were reproduced with a failing test. R7 existed before, but the round 1 fix for `KD-027` made it easier to reach. No outside research was needed: all causes are in this code.

### 2. Plan and what was built

| Step | Change | Files |
| :- | :--- | :--- |
| 1 | Clear the lost microphone's name while the engine runs | `input_reconnect_pass.py` |
| 2 | Export check: not-a-number fails; the carried-over state is compared too | `onnx_exporter.py` |
| 3 | Check for an audio thread again inside the lock | `worker_command_executor.py` |
| 4 | Prepare and reload cached solo copies with the main nodes (`AuditionShadowPool.m_get_nodes() -> list[AudioNode]`) | `audio_pipeline_service.py`, `audition_shadow_pool.py` |
| 5 | Telemetry buffer size derived from the capture limit | `diagnostics_constants.py` |

**Option not taken** (R10): deleting the cached copies. The next solo would then load the model on the audio thread.

**Cost** (R11): about 46 MB of memory for the full buffer, measured with a real packet. Only with `--telemetry`.

### 3. Evidence

| Finding | Test |
| :- | :--- |
| R7 | `test_input_reconnect_pass.py`: a later loss reopens B |
| R8 | `test_onnx_exporter_parity.py`: NaN model refused, installed file unchanged (training environment) |
| R9 | `test_ownership_aware_detach.py`: the command does not run, the caller gets an error |
| R10 | `test_speech_gate_reload.py`: main node and cached copy report the same detector |
| R11 | `test_telemetry_trace_recorder.py`: buffer covers the longest capture |

**Full gate**: 1146 passed, 4 skipped (training environment: 44 of 44). Ruff, Pyrefly, docs drift and frontend checks clean. Golden vectors unchanged.

## Round 3

### 1. Findings

| # | Defect | What goes wrong | Severity |
| :- | :- | :--- | :- |
| R12 | `KD-036` | The speech gate comes back from a bypass open, lets noise through and replays old sound | important |
| R13 | `KD-037` | Push-to-talk presses late while the engine starts | minor |
| R14 | `KD-038` | Two quick clicks on unavailable detectors block the popup | minor |
| R15 | `KD-039` | A missing saved model file blocks every change to the speech gate | important |
| R16 | `KD-040` | Training reports success without any speech clip | important |
| R17 | `KD-041` | Only one author per source is credited | important |

R12 and R13 came from round 1 fixes (`KD-025`, `KD-026`). Measured for R12: 219 ms of noise and a replay peak of 0.8 before, 0 ms and 0 after.

### 2. Plan and what was built

| Step | Change | Files |
| :- | :--- | :--- |
| 1 | `SpeechDecisionEngine.m_forget_decision() -> bool`: back to silence without warm-up; late detector results from before are dropped | `speech_decision_engine.py` |
| 2 | Leaving the chain (bypass or unwiring) empties the delay and closes the gate. Two helpers moved to `utils.py` for the 500-line limit | `speech_gate_node/` |
| 3 | `AudioNode.m_restore_parameter(name, value) -> ServiceResult[bool]`, used when settings are loaded; the speech gate keeps a saved detector and runs the fallback. Solo copies follow | `audio_node.py`, `speech_gate_node.py`, `settings_runtime_hydrator.py` |
| 4 | Hook sees the speech sources in `STARTING` too | `speech_gate_api_wiring.py` |
| 5 | Popup decides after the last reply and returns to the last accepted value | `wsPopup.ts` |
| 6 | Training checks for speech clips, a working teacher and speech labels; every credit is written | `tools/vad_training/` |

**Options not taken**
- R12, keeping the warm-up but closing the gate: speech right after switching on would stay muted for about 200 ms longer.
- R15, sending the webapp the detector that is really running: the saved choice would be lost at the next edit.

### 3. Evidence

| Finding | Test |
| :- | :--- |
| R12 | `test_speech_gate_hook_state.py`: bypass and unwire, with and without speech before, noise and silence after; observe mode stays transparent |
| R13 | `test_engine_stale_worker_handoff.py`: sources visible while the loopback device opens |
| R14 | Script with seven reply orders (the webapp has no test runner) |
| R15 | `test_speech_gate_reload.py`: edits and bypass work, a solo copy works, choosing a missing model is still refused |
| R16, R17 | `test_vad_trainer.py`, `test_dataset_manifest.py` |

**Full gate**: 1154 passed, 4 skipped (they need `torch`); training environment 48 of 48 in `tests/test_tools`; ruff, pyrefly, docs drift and the frontend checks without findings.

## Round 4

### 1. Findings

| # | Defect | What goes wrong | Severity |
| :- | :- | :--- | :- |
| R18 | `KD-042` | A Silero download does not help a speech gate whose ResonantVAD model is missing | important |
| R19 | `KD-043` | A saved detector name in other letter case leaves mixed settings | important |
| R20 | `KD-044` | Pauses in singing clips are labelled as singing | important |
| R21 | `KD-045` | The training requirements allow PyTorch versions that cannot export | important |

R19 came from the round 3 fix for `KD-039`.

### 2. Research

| # | Result |
| :- | :--- |
| R20 | Kroher et al. treat a frame as silent when it is at least 35 dB below the loudest one in the recording ([arXiv:1807.00069](https://arxiv.org/pdf/1807.00069), section 2.1). That fails in clips with louder noise, so the noise floor of the clip is used as well. That addition is ours, not from the paper |
| R21 | `external_data` is missing in [2.4](https://github.com/pytorch/pytorch/blob/v2.4.0/torch/onnx/utils.py) and present in [2.5](https://github.com/pytorch/pytorch/blob/v2.5.0/torch/onnx/__init__.py). Safe checkpoint loading needs 2.10 ([CVE-2026-24747](https://nvd.nist.gov/vuln/detail/CVE-2026-24747)) |

### 3. Plan and what was built

| Step | Change | Files |
| :- | :--- | :--- |
| 1 | `m_prepare_runner` also serves a gate that runs a stand-in; `m_reload_runner` reports success when a model runs, not for the simple detector | `speech_decision_engine.py` |
| 2 | `m_restore_parameter` stores the normalized name | `speech_gate_node.py` |
| 3 | `Vad_Singing_Labels(clip, excerpt) -> np.ndarray` and `Vad_Frame_Level_Db(audio) -> np.ndarray` | `vad_dataset/utils.py`, `vad_training_constants.py` |
| 4 | `torch>=2.10`, `torchaudio>=2.10` | `requirements-training.txt` |

**Options not taken**
- R20, a fixed higher level such as -50 dBFS: wrong for quiet recordings and for loud rooms.
- R20, the limit from the 2 s excerpt only: an excerpt that is one long pause would again count as singing.

### 4. Evidence

| Finding | Test |
| :- | :--- |
| R18, R19 | `test_speech_gate_reload.py`, both failed before the fix; also with a download that cannot be loaded |
| R20 | `test_vad_dataset.py`: three noise and voice levels, an excerpt that is only a pause, singing without pauses, fading, padding, digital silence |
| R21 | Signatures compared in the PyTorch source; export tests pass with 2.16 |

**Full gate**: 1161 passed, 4 skipped (they need `torch`); training environment 52 of 52 in `tests/test_tools`; ruff, pyrefly, docs drift and the frontend standards check without findings.

## Round 5 (2026-12-20)

### 1. Findings

| # | Defect | What goes wrong | Severity |
| :- | :- | :--- | :- |
| R22 | `KD-046` | Cancel cannot return to a saved detector whose model is missing; every change is refused again | important |
| R23 | `KD-047` | Audio restarts on the old microphone although a new one is saved | important |
| R24 | `KD-048` | A refused toggle also undoes the valid one clicked after it | important |
| R25 | `KD-049` | The heartbeat test fails about every second run | important |

R22 to R24 were left open by earlier fixes (`KD-039`, `KD-027`, `KD-038`). All four come from this project's own code, so no outside sources were needed.

### 2. Plan and what was built

| Step | Change | Files |
| :- | :--- | :--- |
| 1 | The decision engine remembers the saved backend and accepts it again; loading settings clears it | `speech_decision_engine.py` |
| 2 | `AudioEngineService.m_reconfigure(new_config, is_saved=False)`; the settings loader and the output routing pass `True` | `audio_engine_service.py`, `settings_runtime_hydrator.py`, `output_routing_controller.py` |
| 3 | The reconnect pass looks the microphone up again when the configured or saved one changed | `input_reconnect_pass.py` |
| 4 | Queue for popup toggles; OK waits for it, Cancel drops what is still waiting and sends the old state last | `wsPopup.ts` |
| 5 | The test ends on a release and polls for the heartbeat | `test_m13_vad_hook_api.py` |

**Options not taken**
- R23, always keeping the new configuration: `PUT /api/global` does not save a refused change, so the engine would run on a microphone that is not in the settings.
- R23, always using the saved name in the reconnect pass: when the saved microphone was absent at start, the app runs on another one and must wait for that one.
- R24, undoing every waiting toggle: that is the defect.

### 3. Evidence

| Finding | Test |
| :- | :--- |
| R22 | `test_speech_gate_reload.py`: preview and Cancel, rollback, and a missing model that is not saved is refused |
| R23 | `test_input_reconnect_pass.py`: saved and refused change, with the old microphone lost before or not |
| R24 | Script with eleven click orders, including OK, Cancel and a slider moved while waiting. It found a gap in the first version of the queue (a valid toggle was sent with a refused one waiting behind it), fixed before this entry |
| R25 | Six runs in a row |

**Full gate**: 1166 passed, 4 skipped (they need `torch`); training environment 52 of 52 in `tests/test_tools`; ruff, pyrefly, docs drift and the frontend checks without findings.

## Round 6 (2026-12-20)

### 1. Finding

| # | Defect | What goes wrong | Severity |
| :- | :- | :--- | :- |
| R26 | `KD-050` | Without the Silero model, previewing Heuristic and pressing Cancel blocks every change to the speech gate | important |

This is the third form of one problem (`KD-039`, `KD-046`). The earlier fixes each covered one way into it. This one covers the rule itself: a state the gate once accepted must be accepted again.

### 2. Plan and what was built

| Step | Change | Files |
| :- | :--- | :--- |
| 1 | The engine keeps the set of backends configured since the settings were loaded, starting with the default | `speech_decision_engine.py` |
| 2 | The notice names the detector that runs | `RaSpeechGateLiveCard.vue` |

**Option not taken**: accepting every missing model. A click on ResonantVAD without its file would then look successful.

### 3. Evidence

- `test_speech_gate_reload.py`: the default Silero without its model, fresh and after loading settings, two previews in a row; ResonantVAD is still refused.
- Random sequences of previews, refused changes with rollback, returns to earlier states, reloads and solo copies: 400 sequences, 4957 checks, no violation.

**Full gate**: 1167 passed, 4 skipped (they need `torch`); ruff, pyrefly, docs drift and the frontend checks without findings.

## Round 7 (2026-12-20)

### 1. Findings

| # | Defect | What goes wrong | Severity |
| :- | :- | :--- | :- |
| R27 | `KD-051` | A late Cancel puts old values over a newer edit | important |
| R28 | `KD-052` | A forced push-to-talk release still says `ACTIVE` | important |
| R29 | `KD-053` | The benchmark shows noise scores without any noise | important |

R27 came from the round 5 fix for `KD-048`.

### 2. Plan and what was built

| Step | Change | Files |
| :- | :--- | :--- |
| 1 | `syncNodeParams` sends the updates of one node one after another and takes the state at call time; a newer slider preview replaces a waiting one | `wsSync.ts` |
| 2 | Cancel sends the old state at once; the order does the rest | `wsPopup.ts` |
| 3 | A forced release sets state `SILENT` and probability 0 | `vad_edge_publisher.py` |
| 4 | With a fixed SNR, an item without usable noise is an error; the benchmark leaves out empty SNR rows and the command line prints why | `vad_dataset.py`, `vad_benchmark.py`, `vad_training_cli.py` |

**Options not taken**
- R27, dropping the late Cancel when the popup was opened again: the node would keep a toggle the user cancelled if they then change nothing.
- R29, failing the whole benchmark: the scores without fixed SNR are still valid.

### 3. Evidence

| Finding | Test |
| :- | :--- |
| R27 | Script against a slow stand-in server, five cases |
| R28 | `test_speech_gate_hook_state.py`, event and snapshot after a bypass |
| R29 | `test_vad_benchmark.py`, four kinds of noise clips |

**Full gate**: 1171 passed, 4 skipped (they need `torch`); training environment 56 of 56 in `tests/test_tools`; ruff, pyrefly, docs drift and the frontend checks without findings.

## Round 8 (2026-12-20)

### 1. Findings

| # | Defect | What goes wrong | Severity |
| :- | :- | :--- | :- |
| R30 | `KD-054` | A reconnecting push-to-talk client can drop the snapshot and keep the wrong key state | important |
| R31 | `KD-055` | Failed validation counts as an empty validation split | important |
| R32 | `KD-056` | 8-bit WAV clips load with an offset of 0.5 | important |

While fixing R30, a second gap showed up: a node that vanished while the client was offline was missing from the snapshot. It is part of the same fix.

### 2. Plan and what was built

| Step | Change | Files |
| :- | :--- | :--- |
| 1 | The snapshot uses the hook's own sequence numbers and lists released nodes as inactive | `vad_hook_broadcaster_service.py` |
| 2 | `m_validate` raises on errors and when more than half of the items are unusable; `m_train` uses the training loss only for an empty split | `vad_trainer.py` |
| 3 | Unsigned samples are centred before scaling | `vad_dataset/utils.py` |

**Option not taken**: skipping validation errors with a warning. The result would be a checkpoint that nobody checked.

### 3. Evidence

| Finding | Test |
| :- | :--- |
| R30 | `test_vad_hook_broadcaster_service.py`: vanished node, node that came back, edge not sent yet |
| R31 | `test_vad_trainer.py`: crash and unreadable clips in validation, no checkpoint left behind |
| R32 | `test_vad_dataset.py`: three sample formats, silence and tone |

**Full gate**: 1175 passed, 4 skipped (they need `torch`); training environment 61 of 61 in `tests/test_tools`; ruff, pyrefly, docs drift and the frontend checks without findings.

## Round 9 (2026-12-20, last round)

### 1. Findings

| # | Defect | What goes wrong | Severity |
| :- | :- | :--- | :- |
| R33 | `KD-057` | Detect Only does not take effect on a closed speech gate | important |
| R34 | `KD-058` | OK can save an option clicked while it waits | important |
| R35 | `KD-059` | The benchmark can mix in silence as noise | important |

The bypass case of R33 came from the round 3 fix for `KD-036`; in silence it was there before. Its new test also found a click when switching to Detect Only while speaking, fixed with it.

### 2. Plan and what was built

| Step | Change | Files |
| :- | :--- | :--- |
| 1 | Pending mode and lookahead are applied at the start of a block; a block is copied only without a ramp | `speech_gate_node.py` |
| 2 | OK checks again after waiting | `wsPopup.ts` |
| 3 | Silent noise excerpts are drawn again | `vad_augmenter.py`, `vad_dataset.py` |

### 3. Evidence

| Finding | Test |
| :- | :--- |
| R33 | `test_speech_gate_hook_state.py`: exact output after the switch, largest step below 0.02 (0.37 before) |
| R34 | Script, a toggle clicked while OK waits |
| R35 | `test_vad_augmenter.py`, 200 draws |

**Full gate**: 1180 passed, 4 skipped (they need `torch`); training environment 62 of 62 in `tests/test_tools`; ruff, pyrefly, docs drift and the frontend checks without findings.
