# Milestone 10 code review: High-Pass Filter (2026-12-19)

**Verdict**: the filter design is correct and the code passes every rule gate, but three user-visible defects are open (`KD-020` to `KD-022`). Task 10-001's "Implementation code review" box stays open until they are fixed.

Source code was not changed by this review. Tests and documents were.

**Priority (maintainer, 2026-12-19): fix `KD-020`, `KD-021` and `KD-022` ASAP.** Research dossiers: [slope change lost on reset](../dsp_research/hpf_slope_latch_reset.md), [bypass thump and click](../dsp_research/hpf_bypass_transients.md), [presets keep the old Q](../dsp_research/hpf_preset_q_completeness.md).

> **Update (2026-12-19, later the same day)**: F1 (`KD-020`) and F2 (`KD-021`) are fixed in [Task 10-002](../plans/m10_002_click_free_bypass_plan.md). F2 turned out to be a gap in `AudioNode` that affected every processing node, so the fix is in the DSP library and covers `hpf`, `gate`, `comp`, `limiter` and `aec`. F3 (`KD-022`), C1, C2, D1, D2, D5 and the open test gaps are fixed in the [review fix loop](../plans/code_review_fixes_2026-12-19_plan.md). The text below is the original review.

## 1. What was reviewed

| Commit | Content |
|---|---|
| `3fcb816` | Research dossier, plan v2.0 |
| `84beb85` | Implementation, docs-deck Plan tab, tests |

The M10 DSP and node files have not changed since `84beb85`. Files in scope:

- **DSP**: `src/dsp_math/` `high_pass_sos_designer`, `smoothed_high_pass_cascade`, `high_pass_slope_crossfader`, `parametric_crossfader`, plus edits to `biquad_sos_cascade` and `parameter_smoother`
- **Node**: `src/dsp_nodes/highpass/`, its row in `DefaultNodeCatalog`, and `HPF_FIELDS`
- **Webapp**: `PanelHpf.vue`, `nodePresets.ts`, `overarchingPresets.ts`, `clarifications.ts`, `eqCanvas.ts`
- **Tests and docs**: all M10 tests, plan, specification, manual Test Case 18

The docs-deck Plan tab that shipped in the same commit was only checked through its gates, not line by line.

## 2. Defects (all reproduced by a test)

| # | Severity | Where | Finding | Measured |
|---|---|---|---|---|
| F1 `KD-020` | important | `high_pass_slope_crossfader.py` `m_reset`, `m_configure` | A slope change waiting for a running fade is dropped by a reset or sample-rate update, including the one at engine start. The UI and telemetry show the new slope; the audio keeps the old one | Shown 6 dB/oct, gain at fc/2 is -24.09 dB instead of -6.99 dB |
| F2 `KD-021` | important | `high_pass_filter_node.py` (no `m_set_enabled` override) | Turning the filter back on after a bypass replays old filter state as a low-frequency thump. Found later by the research: turning the bypass on also clicks | Silence in gives up to a 0.81 peak out; with signal, up to 1.68 x the input peak. Bypass-on click: -4.7 dBFS above 1 kHz |
| F3 `KD-022` | important | `hpf_preset_catalog.py`, `nodePresets.ts`, `overarchingPresets.ts` | Presets set cutoff and slope but not `qFactor`, so in Advanced mode the old resonance stays | After Q = 2, every preset boosts its cutoff by +6.02 dB instead of cutting 3.01 dB |

F3 is hard to undo by hand: the Q slider moves in steps of 0.05 from 0.5, so once it has been moved the neutral 0.707 can't be selected again (only 0.70 or 0.75).

## 3. Disparities between code, UI and documents

| # | Where | Disparity | State |
|---|---|---|---|
| D1 | `clarifications.ts` `hpf_slope` | Help text calls 12 dB/oct the default; the default is 18 dB/oct. It also omits 6 dB/oct as the gentlest choice | open |
| D2 | `PanelHpf.vue` | Labels 12 dB/oct "Standard", although the default is 18 | open |
| D3 | `eqCanvas.ts` `drawHpfCurve` | The Advanced curve ignores slope and Q. Accepted as plan decision O1; `m_get_magnitude_response_db()` exists for it but nothing calls it | accepted |
| D4 | `MANUAL_TESTING_PLAN.md` Test Case 18 | Described the old 7-node chain with the compressor before the limiter | fixed in this review |
| D5 | `m10_high_pass_filter_plan.md` | Section 2 lists `Hpf_Validate_Param`, which does not exist (validation is in `HpfParameterConfig.m_parse`). Sections 0 and 7 show the chain from before 2026-12-08 | open |
| D6 | `milestones.json`, `BACKLOG.md` | M10 has status `done` with code review and manual test still unticked, and Test Case 18 has no `BACKLOG.md` entry | maintainer decision |

## 4. Rule compliance

| Rule | Result |
|---|---|
| Ruff, Pyrefly, `tests/architecture/`, docs drift check | pass, 0 errors |
| One class per file and directory, line limits, naming, explicit returns, no `return` in `finally` | pass |
| Layering, no node-to-node imports, formulas only in `dsp_math` | pass |
| Research gate, plan approval, golden vectors appended and not re-recorded | pass |
| Commits signed, subject line only | pass |
| "Never consume a function's return value without a guard" | **not met** (C1) |
| No per-block allocation in audio processing | known exception: `sosfilt` allocates, 16 times per 512-sample block while a parameter ramps. Accepted in plan section 6.5 |

- **C1 (minor)**: `HighPassFilterNode.m_set_parameter` ignores the results of `m_request_order` and `__m_apply_targets` and always reports success. `m_set_sample_rate` ignores `m_configure`, and `m_request_order` ignores three results while it prepares the standby cascade. Validated input does not trigger a failure today, but one would be silent. `KD-019` fixed the same pattern in the output stages.
- **C2 (minor)**: unused code: `HpfConstants.BASIC_GENTLE_HZ`, `BASIC_STANDARD_HZ`, `BASIC_HEAVY_HZ` and `SmoothedHighPassCascade.DEFAULT_SUB_BLOCK`.

## 5. Test gaps found

| Gap | Action |
|---|---|
| `test_t_node_11_sample_rate_change` never calls `m_set_sample_rate`; it builds new nodes. This is how F1 was missed | T-REV-01, T-REV-03 |
| The docstring of `test_t_node_04_presets` says the catalog is compared with the webapp; it is only compared with test constants | T-REV-07 reads `nodePresets.ts` |
| No bypass on/off test, and no preset test starting from Advanced mode | T-REV-04 to 06, T-INT-02 |
| `SmoothedHighPassCascade` and `HighPassSlopeCrossfader` had no direct unit tests | T-SHC-01 to 06, T-HSX-01 to 05 |
| `hpf` was missing from the CLI-chain and app-settings integration tests | added to `IntegrationConstants.NODE_FLAGS` |
| Most M10 tests still load the node through `MilestonePlanLoader`, which skips them if the class can't be found. A lost export would look like skips, not failures | open; import directly instead |

## 6. Tests added

| File | IDs | Kind |
|---|---|---|
| `tests/test_dsp_math/test_smoothed_high_pass_cascade.py` | T-SHC-01 to 06 | unit |
| `tests/test_dsp_math/test_high_pass_slope_crossfader.py` | T-HSX-01 to 05 | unit |
| `tests/test_dsp/test_highpass_review.py` | T-REV-01 to 09 | unit, regression |
| `tests/integration/test_highpass_integration.py` | T-INT-01 to 05 | integration: pipeline, live HTTP updates, settings export and import |
| `MANUAL_TESTING_PLAN.md` Test Case 18 | parts A to C | manual |

The 28 new test cases give 18 passes and 10 expected failures. The expected failures reproduce F1 to F3 and are marked `xfail(strict=True)`: when a defect is fixed, its test fails the suite until the marker is removed.

Run them with:

```powershell
pytest tests/test_dsp_math tests/test_dsp tests/integration -k "high_pass or highpass or cli_chain" -rx
```

## 7. Proposed fixes (not implemented)

Revised after the research; the dossiers have the details.

1. **F1**: in `HighPassSlopeCrossfader.m_reset` and `m_configure`, apply the waiting order before clearing it.
2. **F2**: stage 1, reset the filter on a change from off to on. Stage 2, after an approved plan, a 20 ms blend in both directions. Stage 1 alone leaves the bypass-on click.
3. **F3**: add `qFactor: 0.707` to the three presets in both catalogs, and set it in every `overarchingPresets.ts` entry. Golden vectors for the presets run in Basic mode, so they should stay identical.
4. **C1, C2, D1, D2, D5**: small text and guard changes in the same pass.
