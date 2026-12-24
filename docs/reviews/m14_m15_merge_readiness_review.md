# M14 and M15 equalizer: merge readiness review

Branch `feature/M-14-M-15-visual_graphic_eq_REBASE_01` against `dev` (merge base `7b81ed65`), started 2026-12-24.

## Brief for every reviewer

**Where**
- Work only in `F:/Projects/Audio pipeline software-eq`. Other checkouts belong to others: never touch them (a fixer that is given a
  temporary worktree works only in that one). Start every command with a `cd` into the worktree.
- Scope: what the branch changed, `git diff 7b81ed65...HEAD -- src tests tools main.py frontend '*.md'`
  (leave out `docs/deck_data`, `docs/plans/deck_data` and built `dist` files: they are generated).
  Problems in untouched code are not findings.
- Binding rules: `AGENTS.md`, `CLAUDE.md`, `CONTRIBUTING.md`, `ARCHITECTURE.md`. Plans:
  `docs/plans/m14_*.md`, `docs/plans/m15_live_spectrum_plan.md`.

**Only what the branch caused** (maintainer rule): before writing a finding, prove it comes from
this branch: the line is added or changed in `git diff 7b81ed65...HEAD` (check with `git blame` or
`git show 7b81ed65:<file>`), or the branch's change is what makes old code wrong. A problem that
`dev` already had is not a finding: do not fix it; mention it in your reply at most.

**Findings format** (one line each, at most 25 per area; group repeats of one pattern)

`- [ ] AREA-NN | must|should | path:line | problem -> fix`

- `must`: breaks a written rule or is a bug. `should`: clear improvement with a concrete payoff.
- No taste-only remarks. Check a claim in the code before writing it down.
- Ticks: `[x]` fixed (commit hash), `[-]` rejected (why), `[?]` needs the user.
- A clean area is a valid result: write `No findings.`

**Editing this file**: change only your own section with a targeted edit, never rewrite the file.
Others edit it at the same time: if an edit fails, read again and retry.

**Research step** (first): read-only. Change nothing except your section. No tests, no commits.

**Fix step** (only when told to start)
- Keep behaviour unless the finding is a bug; a bug fix gets a test that fails without it.
- Clearer wording is yours to make. A new dependency, model or feature, a changed default or
  intended behaviour, or re-recorded golden vectors are not: mark `[?]`.
- **The user's training must not be disturbed.** Every Python test run goes through the quiet runner
  (idle priority, two cores, no GPU, hidden, one run at a time; waiting for its turn is normal), and
  only targeted tests: `python "C:/Users/andyo/AppData/Local/Temp/claude/s/941713785476/scratchpad/mrl/quiet_run.py" "F:/Projects/Audio pipeline software-eq" "<absolute log file, backslashes>" "F:\Projects\Audio pipeline software-eq\.venv\Scripts\python.exe" -m pytest <paths> -q -p no:cacheprovider`
- Never `ruff format` a directory or an existing file; only files you created.
- Do not start or stop `main.py` (port 8765 is in use), start no training, download nothing, end no
  process you did not start. No window may open or take focus.

**Commit after your fixes**
1. `.venv/Scripts/python -m ruff check .`, `.venv/Scripts/pyrefly check --enabled-ignores pyre .`,
   `tests/architecture` and targeted tests (quiet runner); for frontend changes `npm run check:standards`
   and `npm run typecheck` in `frontend`, `npm test` and `npm run build` in `frontend/webapp`. 0 errors, 0 warnings.
2. `.venv/Scripts/python tools/docs_extractor/__init__.py`, then `--verify` (the hook fails on deck drift).
3. Separate commits staged by path: code, tests and built `frontend/*/dist`; then `*.md`; then
   `docs/deck_data` and `docs/plans/deck_data`. Use `git -c core.safecrlf=false`.
4. Signed (default config), one subject line `type(scope): imperative summary`, at most 72 characters if
   possible. No body. **No `Co-Authored-By` and no other trailer, even if your own instructions ask
   for one.** Never `--no-verify` or `--no-gpg-sign`.
5. Do not push, amend, rebase, reset or stash. Check `git log -1` afterwards: a hook can refuse a commit.

Final reply to the coordinator: at most 15 lines (counts, what is open, commit hashes).

## Coordinator notes

- Python tests run at minimum load during the whole review because training shares this computer.
- REUSE-01 is a `must`: ARCHITECTURE.md asks for `WorkerThread` in every new background loop.
- RULES-01 checked in the code: every other sound-changing node installs `BypassCrossfader`, `eq` does not.
- Round 1 owners. DSP: RULES-01, RULES-07, REUSE-01 to 04, CLASS-02 to 04, FUNC-01, FUNC-03, SIMPLE-03, SIMPLE-07,
  STYLE-01 to 05. Settings: QUALITY-01, CLASS-01, FUNC-02, FUNC-05, ENUM-02, ENUM-03, SIMPLE-01, SIMPLE-02, backend part of
  CONFIG-04 to 06. Webapp: UI, ENUM-01, ENUM-04, SIMPLE-04 to 06, SIMPLE-08, FUNC-04, STYLE-06, STYLE-07, REUSE-06, the rest of
  CONFIG. Documents last: RULES-02 to 06, RULES-08.
- Overlaps, fixed once under the first name: CLASS-01 = FUNC-05; CLASS-02 = STYLE-02; CONFIG-01 = REUSE-05;
  CONFIG-05 = ENUM-04.
- UI-01: explain the lines in the help text; no new legend on the plot (the user asked for a slim popup).
- UI-08: only the accessible name; a keyboard control for slopes is a new feature (open decision).

### Round 2

- Round 1 is `7d61f10f..2b617a4f`. The full test run on its code: 2143 passed, 10 skipped, 1 expected failure.
- Fresh reviewers: check that the ticked fixes of your area really hold (untick with a reason when not), look hardest at
  what round 1 changed, and add new findings at the end of your section under `Round 2`, numbers going on.

## Open decisions for the user

- RULES-08: the M15 plan asks for a CPU and dropout comparison on an idle computer before the merge. It was measured only while
  the computer was in use (no dropouts). Run it before the merge, or merge with the open BACKLOG.md item?
- COMMIT-01: four pushed commits mix tests and documents. Suggested: leave the history as it is.
- UI-08: a keyboard or typed control for the slope of a point would be a new feature.

## 1. STYLE

- [x] (15807e10) STYLE-01 | must | src/dsp_nodes/eq/eq_filter_bank/eq_filter_bank.py:54 | `self.__m_gains[0]`/`[1]` are undocumented magic indices for the current and next cascade gain (lines 54-157) -> two named attributes `__m_current_gain`, `__m_next_gain`
- [x] (15807e10) STYLE-02 | must | src/dsp_nodes/eq/eq_node/eq_node.py:161 | cached report is a nested tuple read as `cached[0]`/`cached[1]` -> unpack into `cached_request, cached_report` or named constants
- [x] (15807e10) STYLE-03 | must | src/dsp_nodes/eq/eq_preset_catalog/eq_preset_catalog.py:143 | one-letter name `p` for a preset -> `preset`
- [x] (15807e10) STYLE-04 | must | src/dsp_math/b_spline_interpolator/b_spline_interpolator.py:20 | `x, y, px, py, t` (same `x, y` in circular_arc, catmull_rom, handle_spline interpolators; `t0, t1` at circular_arc_interpolator.py:49) have no inline comment saying what each symbol holds -> add the comments or name them (knot_octaves, knot_gains_db, start_tangent)
- [x] (15807e10) STYLE-05 | should | src/dsp_nodes/eq/eq_designer/eq_designer.py:63 | `removed[:, 1]` (and the `(0, 6)` section width, line 42) are unnamed array indices/widths -> named column/width constants
- [x] (1c30676d) STYLE-06 | must | frontend/webapp/src/workstation/eqPresetStore.ts:54 | many new functions have no doc comment (AGENTS rule 8): `apply`, `choosePreset`, `choosePitch`, `saveAsPreset`, `deletePreset`, `setPresetHidden`; also in eqPresets.ts (`parsePresetKey`, `pitchLabel`, `curveOfKey`, `hiddenPresets`), eqPresetApi.ts, eqCanvas.ts, eqView.ts, spectrumPrefs.ts toggles and `SpectrumStream` -> add one-line comments
- [x] (1c30676d) STYLE-07 | should | frontend/webapp/src/workstation/eqPresets.ts:164 | new opaque parameters `a`, `b` in `near` (also `r` in eqCanvas.ts:51 and eqView.ts:51) -> `first`, `second`, `range`

Round 2:

- [x] (231a8c33) STYLE-08 | must | tests/test_dsp/test_eq_node_spec.py:6 | new tests alias `EqProbe as P` (also test_eq_availability, test_eq_design_edges, test_eq_realtime_spec, test_eq_removal_spec, test_eq_response_spec, test_eq_transitions and tests/test_config/test_eq_settings.py), against AGENTS rule 8 "do not alias classes or imports to 1-letter names" -> import `EqProbe` under its own name
- [x] (275b52e1) STYLE-09 | must | frontend/webapp/src/workstation/wsSync.ts:287 | new functions `sendPreview` and `flushNodePreview` (line 307) have no doc comment (AGENTS rule 8), as do the new test helpers `quietHarness` (tests/eqPlotNotice.test.ts:21), `harness` and `FakeSource` (tests/spectrum.test.ts:158,171) and `withServer` (tests/eqPresets.test.ts:174) -> add one-line comments
- [x] (231a8c33) STYLE-10 | should | tests/test_dsp/test_eq_response_spec.py:44 | nested ternary `2.0 if count < 7 else 0.75 if shape == "gentle" else 1.2` (AGENTS rule 8) -> `if`/`elif` with the limits named

Round 3:

- [x] (339ea2ee) STYLE-11 | must | frontend/webapp/src/workstation/eqPresets.ts:140 | the last new source functions without a doc comment (AGENTS rule 8, nested helpers included): `listed` (140), `numbers` (155), `perBand` (159), `near` (173); eqThrottle.ts `emit` (19), `arm` (26); spectrumPrefs.ts:11 `browserStorage`; spectrumStream.ts `lower` (78), `visible` (80), constructor (95); eqPlotNotice.ts:41 constructor -> one-line comments
- [x] (339ea2ee) STYLE-12 | must | frontend/webapp/tests/eqPresets.test.ts:15 | new test helpers without a doc comment (AGENTS rule 8): eqPresets.test.ts `flat`, `reply`, `library`, `state`, `values` (99), `changed` (133); eqPresetStore.test.ts `resolve` (9), `libraryWith`, `envelope`, `equalizer`, `open` (44); spectrum.test.ts `message` (19), `storage` (125), `blocked` (129), the `FakeSource` methods (165-169), `fire` (188); `fire` in eqPlotNotice.test.ts:39; `token` in eqTheme.test.ts:8; `place` in eqView.test.ts:79 -> one-line comments
- [x] (339ea2ee) STYLE-13 | must | src/dsp_math/sos_response_evaluator/sos_response_evaluator.py:16 | short names with no comment saying what they hold (AGENTS rule 8): `w`, `z1`, `z2` (16-18); `t` in eqView.ts:63; `f` (the band frequencies) in EqCanvas.vue:102 -> inline comment for the maths symbols, `frequencies` for `f`

Round 4: no new findings.

## 2. RULES

- [x] (45f46efe) RULES-01 | must | src/dsp_nodes/eq/eq_node/eq_node.py:52 | `eq` now changes the sound but installs no `BypassCrossfader`, so bypass switches hard (CONTRIBUTING "Make a node's bypass click-free"; no test enforces it) -> install it after `super().__init__` and add an `NodeIds.EQ` case with a non-flat curve to `NODE_CASES` in `tests/support/bypass_test_constants/`
- [x] (docs commit) RULES-02 | must | ARCHITECTURE.md:232 | `eq` is now in the implemented-only default chain (`speech_gate -> eq -> limiter`, see `SmokeConstants.V4_CHAIN`), documents still omit it -> update here, ARCHITECTURE.md:421, README.md:76, GUI_SPECIFICATION.md:278, MANUAL_TESTING_PLAN.md:306/435/456 ("8 active nodes" is now 9)
- [x] (docs commit) RULES-03 | must | ARCHITECTURE.md:570 | layout section still says `(planned: eq/, ...)` and lists none of the new classes: `dsp_nodes/eq/*`, the new `dsp_math` analyzers and interpolators, `AudioTapFanOut`, `IResponseCurveNode`, the four `eq_*preset*` config classes, `spectrum_bootstrapper` (app count 29 is now 30) -> update section 10
- [x] (docs commit) RULES-04 | should | ARCHITECTURE.md:634 | the new HTTP surface is not described: no doc names `/api/eq/presets`, `EqPresetController` or settings schema 8; the M14 section also sits unnumbered after "12. Cross-Reference" -> move it before section 12 and add the preset library and routes
- [x] (docs commit) RULES-05 | should | POC_DEVELOPMENT_PLAN.md:83 | M14 row still says "Biquad Peaking EQ + 4 curve types", M14 and M15 rows say "Pending" (also `milestones.json` status) although implemented with manual testing open; the Task 14-001 heading names the nonexistent `src/dsp_nodes/eq/node.py` -> update the rows and heading, regenerate the deck data
- [x] (docs commit) RULES-06 | should | CHANGELOG.md:24 | M15 and M14 headings say "integration ... testing open" while POC_DEVELOPMENT_PLAN ticks integration testing and BACKLOG says integration tests pass -> make them agree (see RULES-07)
- [x] (f3f32b75) RULES-07 | should | tests/integration | no integration test runs `EqNode` with a non-flat curve (the chain test uses the flat default, i.e. identity) or the spectrum path, and M15 has no smoke test, although both tasks tick "Integration testing" and "Smoke tests" (CONTRIBUTING: integration coverage when a node joins the default chain) -> add one integration test (shaped EQ in the pipeline with the spectrum tap) marked for M15 smoke too
- [x] (docs commit) RULES-08 | should | docs/plans/m15_live_spectrum_plan.md:120 | the plan requires the CPU/dropout comparison in the real engine on an idle computer before the merge; no result or open item is recorded (BACKLOG M15 entry, Test Case 30 lack it) -> [?] run it, or record it in BACKLOG.md as open

Round 2:

- [x] (docs commit) RULES-09 | should | KNOWN_DEFECTS.md:71 | "the current default chain is again ... speech_gate -> limiter" and line 467 give the chain without `eq`, which this branch added (missed by RULES-02) -> add `eq` to both
- [x] (231a8c33) RULES-10 | should | tests/smoke/test_smoke_nodes.py:86 | CONTRIBUTING asks a new node for a smoke test in `tests/smoke/`; `EqNode` has none there (only the smoke-marked integration file), and the passthrough test still builds its stub as `"eq"` -> add a short `EqNode` smoke test (shaped curve on the vocal) and give the stub another id

Round 3: no new findings.

Round 4: no new findings.

## 3. COMMIT

- [?] COMMIT-01 | should | f255a97d, 637f8bfc, f7876b10, c72fb954 | each mixes tests with `*.md` docs, against the user's rule of 2026-12-21 (code, docs, deck in separate commits) -> history is pushed: user decides between leaving it (suggested) and rewriting or squash-merging

Checked, clean: all commits signed (G), one subject line, no body, trailer, co-author, fixup/WIP or merge commit; only one subject over 72 characters (76, within "ideally"); branch level with `origin/dev` (0 behind, `git merge-tree` without conflicts) and with its upstream.

Round 2: no new findings.

Round 3: no new findings.

Round 4: no new findings.

## 4. ENUM

- [x] (1c30676d) ENUM-01 | should | frontend/webapp/src/components/panels/PanelEq.vue:13 | The six curve type codes of backend `CurveType` are bare strings in the frontend (`CURVES` list and `'pchip'` fallback :32, `'handles'` in panels/EqCanvas.vue:52, `'pchip'` in constants/pipelineDefaults.ts:112 although `BUILTIN_CURVE_TYPE` exists; `curveType: string` in workstation/eqPresets.ts:10) -> one `EqCurveType` union with named values and the labelled list in constants, used by all of them.
- [x] (c83de363) ENUM-02 | should | src/config/settings_schema_migrator/utils.py:373 | `"pchip"` is typed out although `CurveType` exists, also in default_settings_factory.py:152 (both lines new) -> `CurveType.PCHIP.value`.
- [x] (a8fdb8cf) ENUM-03 | should | src/config/eq_preset_library_constants/eq_preset_library_constants.py:15 | The preset id `"flat"` is written in the catalog (eq_preset_catalog.py, `EqVoicePreset("flat", ...)`), in `FIXED_PRESET_ID` and in settings_schema_migrator/utils.py:67 -> define it once on `EqPresetCatalog` and use it in all three.
- [x] (1c30676d) ENUM-04 | should | frontend/webapp/src/workstation/eqMath.ts:44 | The band lists are written twice: `NAMED_BANDS[10]` again in constants/pipelineDefaults.ts:110 (and in default_settings_factory.py:150, which copies `EqConstants.DEFAULT_FREQUENCIES`), and the counts `[7, 10, 15]` again as chips in PanelEq.vue -> `bandFrequencies(10)`, `EqConstants.DEFAULT_FREQUENCIES`, and chips from the `NAMED_BANDS` keys.

Round 2: no new findings.

Round 3: no new findings.

Round 4: no new findings.

## 5. CLASS

- [x] (a8fdb8cf) CLASS-01 | should | src/config/tolerant_settings_loader/utils.py:112 | `Config_Merge_Eq_Presets` (with a nested `reject`) re-implements the section reading of `EqPresetLibraryModel.s_FromDict` (eq_preset_library_model.py:144) as a loose function -> one `EqPresetSectionReader` class that walks the section and reports problems, used by load and import.
- [x] (15807e10) CLASS-02 | should | src/dsp_nodes/eq/eq_node/eq_node.py:83 | `EqNode` also schedules designs (worker or inline) and builds and caches the response report (:156, helper `Eq_Make_Report` in utils.py), calling `EqDesigner.s_Design` with the same error handling twice -> move the report cache into an `EqResponseReporter` class and give inline design one home.
- [x] (15807e10) CLASS-03 | should | src/dsp_nodes/eq/eq_designer/eq_designer.py:136 | `EqDesigner` does both the curve fit and the removal filters (`s_AppendRemovals`, stop-band choice, clipping at low rates) -> move removal design (with `s_Silence`) into an `EqRemovalDesigner` class.
- [x] (db6c8c74) CLASS-04 | should | src/visualizer/spectrum_analyzer_service/spectrum_analyzer_service.py:20 | the service depends on the concrete `SpectrumTap` (AGENTS.md DIP) -> a small reader interface (arm, flush, skip, read, block length, drops) that `SpectrumTap` implements.

Round 2: no new findings.

Round 3: no new findings.

Round 4:

- [x] (d4ce5f15) CLASS-05 | should | src/config/tolerant_settings_loader/tolerant_settings_loader.py:252 | the branch gave the generic loader a second job, the equalizer import rules (`__m_find_refusals`, `__m_is_preset_outdated`: which curve and preset name may be taken over), grown in rounds 2 and 3; the file went from 369 to 457 lines (hard limit 500) -> move both into an `EqCurveImportRules` class that the loader calls

## 6. REUSE

- [x] (45f46efe) REUSE-01 | must | src/dsp_nodes/eq/eq_design_worker/eq_design_worker.py:34 | hand-made thread lifecycle duplicates `src/common` WorkerThread (already on dev), and `m_stop` drops the thread handle even when the join times out, so a restart can run two designers -> use WorkerThread
- [x] (15807e10) REUSE-02 | should | src/dsp_math/eq_section_designer/eq_section_designer.py:59 | dB to linear written inline (also line 137, with a second divisor constant) -> `DspUnitConverter.s_DbToLinear(abs(gain_db))` and `s_DbToLinear(gain_db / 2)`
- [x] (15807e10) REUSE-03 | should | src/dsp_nodes/eq/eq_filter_bank/eq_filter_bank.py:59 | ms to samples written inline -> `DspUnitConverter.s_MsToSamples(EqConstants.WARMUP_MS, rate)`
- [x] (db6c8c74) REUSE-04 | should | src/api/base_sse_stream_service/base_sse_stream_service.py:3 | the new shared SSE base, and spectrum_stream_service.py:138,184, take generic values (content type, keep-alive, retry, channel capacity, join timeout) from the telemetry feature's constants -> move them to an SSE-wide constants class used by all three streams
- [x] (1c30676d) REUSE-05 | should | frontend/webapp/src/workstation/eqView.ts:6 | `FULL_SCALE_DB = 18` repeats `EQ_MAX_DB = 18` (eqGeometry.ts:4), and eqCanvas.ts repeats the range in `GRID_DB` -> derive the plot scale from `EQ_MAX_DB`
- [x] (1c30676d) REUSE-06 | should | frontend/webapp/package.json:11 | the new `node --test` on `.ts` files (with `registerHooks`) needs Node 22.18 or later, while the docs only say "Node.js 22" and nothing pins it -> add `engines.node` and state the minimum in CONTRIBUTING.md

Round 2: no new findings.

Round 3: no new findings.

Round 4: no new findings.

## 7. UI

- [x] (9144bf9f) UI-01 | should | frontend/webapp/src/workstation/eqCanvas.ts:115 | New canvas shows a thick blue and a thin green line plus red shading with nothing saying what they mean (base drew one line) -> small legend or help text: your curve, what you really get, removed
- [x] (9144bf9f) UI-02 | should | frontend/webapp/src/workstation/eqGeometry.ts:16 | Points and fader badges show HP / LP / CUT, unexplained jargon; the eq_faders help (constants/clarifications.ts:375) still describes only boost/cut peaking bands -> explain in the help that -18 dB removes the band and what each tag means, add a title on the badge
- [x] (9144bf9f) UI-03 | should | frontend/webapp/src/components/panels/EqCanvas.vue:113 | Cursor is always grab/crosshair: with Lock Gain on and frequency fixed nothing moves but it still offers grab (base showed not-allowed, ns-resize, ew-resize, grabbing) -> restore cursor per lock state
- [x] (9144bf9f) UI-04 | should | frontend/webapp/src/workstation/eqCanvas.ts:113 | Offline or when the curve reply fails the plot shows bare points and no line, with no message (base drew the line itself; wsSync.ts refreshEqResponse swallows the error) -> show "Curve needs the running app" / "Curve could not be loaded" on the plot
- [x] (9144bf9f) UI-05 | should | frontend/webapp/src/components/EqPresetBar.vue:70 | While offline or after a failed load the disabled list reads "Custom" although a preset may be loaded; a failed load has no retry -> placeholder "Not available", add Try again
- [x] (9144bf9f) UI-06 | should | frontend/webapp/src/workstation/spectrumStream.ts:119 | Spectrum on but stream refused, failed or silent looks the same as broken: empty plot, no text (capacity 503 included) -> short "Waiting for voice" / "Spectrum not available" state
- [x] (9144bf9f) UI-07 | should | frontend/webapp/src/styles/ws-8-eq-faders.styl:14 | outline: none removes the native focus ring of the faders; focus only turns the handle from light accent to text colour, as on hover -> visible :focus-visible outline
- [x] (9144bf9f) UI-08 | should | frontend/webapp/src/components/panels/EqCanvas.vue:144 | Tangent handles (new) can only be dragged: no keyboard or typed way to set a slope, and the canvas has no accessible name -> aria-label on the canvas naming the faders as keyboard route, plus key or field control for slopes
- [x] (9144bf9f) UI-09 | should | frontend/webapp/src/workstation/eqCanvas.ts:44 | New frequency grid labels use #3a4459 on the near-black plot, about 2:1 contrast (dB labels #54627d about 3:1) -> use var(--text-muted)
- [x] (9144bf9f) UI-10 | should | frontend/webapp/src/components/panels/PanelEq.vue:175 | New Output gain slider and faders announce no meaningful name (slider label text includes the changing value; faders have none, the frequency is separate text) -> aria-label "Output gain" and "<freq> gain", aria-valuetext in dB

Round 2:

- [x] (275b52e1) UI-11 | should | frontend/webapp/src/workstation/spectrumFeed.ts:31 | The plot says "Waiting for voice" also when no audio reaches the equalizer at all (live audio not running, equalizer not in the chain): the backend sends `active: false` (SpectrumAnalyzerService.m_next_frame) but the page ignores it, so speaking changes nothing -> when the frame is inactive, say so (e.g. "No live audio reaching the equalizer"), keep "Waiting for voice" for active but silent

Round 3: no new findings.

Round 4: no new findings.

## 8. QUALITY

- [x] (0b4ea43d) QUALITY-01 | should | src/config/settings_runtime_hydrator/settings_runtime_hydrator.py:107 | saved eq lists that break a cross-field rule (different lengths, bands < 4.9 Hz apart; hand-edited or damaged settings.json at startup) fail the batch, but every single value passes, so they are set one by one with no rejected entry: the node never designs (sound stays flat while the UI shows the gains), and partial updates and profile apply are refused -> when the batch fails with no invalid key, keep the node's defaults for the eq lists and report it as a warning

Round 2:

- [x] (7f73858c) QUALITY-02 | must | src/config/tolerant_settings_loader/tolerant_settings_loader.py:89 | importing a file whose eq lists do not fit together (e.g. only `gains` with 7 entries onto a 10-band curve): every value is in domain, so the report counts them applied and the toast says success, hydration then clears the node and drops all eq lists (settings_runtime_hydrator/utils.py:148), and `m_strip_invalid_params` persists the loss, so the user's current curve becomes flat; `importSettingsFile` never shows `data.hydration` warnings. Every other refused import value keeps the current one -> in the node merge, check the merged eq params (`EqParameterConfig.m_check_consistency`); on failure keep the current `BAND_KEYS` and `active_preset` and record them REJECTED in the report; test on the import endpoint

Round 3:

- [x] (1026c8ca) QUALITY-03 | should | src/config/tolerant_settings_loader/tolerant_settings_loader.py:250 | importing a usable curve without `active_preset` (e.g. only `params.gains`), or `active_preset` without a curve, is accepted and leaves a preset name next to another curve in the saved settings and the next export (nothing on the backend clears it; only the popup guard hides it, showing Custom, and it is saved only if the popup is applied) -> in the node merge, when the curve changes and the entry names no preset, clear `active_preset`; for a name alone, decide the same way (keep the current one unless the library curve matches); assert it in test_a_list_that_fits_the_current_bands_is_taken_over -- round 4: holds for files of the current schema, not for older ones: `Config_Upgrade_V7_Eq_Preset` (settings_schema_migrator/utils.py:74) turns a name into an explicit null even when the entry holds no curve, so `{"schema_version": 6, "nodes": {"eq": {"active_preset": "walkie"}}}` is reported applied and clears the current preset name instead of being refused (only hand-made partial files) -> set the null only when the entry holds curve params, otherwise drop the key or leave it to the loader; test with `version=6` -- coordinator: accepted as it is; the upgrade turns every older preset name into Custom on purpose, the sound is unchanged and no wrong name appears

Round 4: no new findings.

## 9. SIMPLE

- [x] (a8fdb8cf) SIMPLE-01 | should | src/config/eq_own_preset/eq_own_preset.py:45 | `m_get_curve` has no caller at all (src, tools or tests; readers use `m_to_dict`) -> delete it.
- [x] (a8fdb8cf) SIMPLE-02 | should | src/config/eq_preset_library_service/eq_preset_library_service.py:126 | `m_rename` and `m_set_hidden` are used only by tests; the controller calls `m_update` -> delete both and have the tests call `m_update` (the M14-002 plan line 50 names them: update it too).
- [x] (15807e10) SIMPLE-03 | should | src/dsp_nodes/eq/eq_node/eq_node.py:142 | the app loads presets by writing parameters; `m_apply_preset` with `s_GetPreset`, `s_References`, `m_list_references` and `PITCH_SEPARATOR` has no production caller (tests only; `HighPassFilterNode.m_apply_preset` on base is the only precedent) -> drop them and let tests build parameters from `PRESETS`, or keep on purpose and reject.
- [x] (1c30676d) SIMPLE-04 | should | frontend/webapp/src/workstation/eqMath.ts:82 | `presetLists(gains, count)` is only ever called with 10 gains and count 10 (six calls in overarchingPresets.ts); the resample branch is reached by tests only -> drop the `count` parameter and the branch.
- [x] (1c30676d) SIMPLE-05 | should | frontend/webapp/src/workstation/wsSync.ts:279 | the `eqGeneration` counter travels through the throttle only so that cancel can drop a waiting value -> give `Throttle` a `cancel()` that clears `pending`; remove the counter and the wrapper object.
- [x] (1c30676d) SIMPLE-06 | should | frontend/webapp/src/styles/ws-3-eq-forms.styl:404 | `.ra-fader-filter-badge.ra-badge-hp` is dead: the branch's PanelEq.vue no longer sets `ra-badge-hp` (base did) -> delete the rule.
- [x] (db6c8c74) SIMPLE-07 | should | src/visualizer/spectrum_constants/spectrum_constants.py:7 | `EQ_NODE_ID = "eq"` repeats `NodeIds.EQ` from dsp_core, and `SpectrumTap` takes it as a `node_id` default -> use `NodeIds.EQ` and remove the constant.
- [x] (1c30676d) SIMPLE-08 | should | frontend/webapp/src/workstation/eqPresetStore.ts:16 | `loading` is derivable: it is true exactly while the popup's library is null and `error` is empty -> compute it in EqPresetBar.vue and drop the stored flag.

Round 2:

- [x] (231a8c33) SIMPLE-09 | should | src/config/eq_own_preset/eq_own_preset.py:45 | `m_is_hidden` has no caller in src, tools or tests (readers use `m_to_dict`), like `m_get_curve` of SIMPLE-01 -> delete it.

Round 3:

- [x] (2e959620) SIMPLE-10 | should | src/dsp_nodes/eq/eq_node/eq_node.py:46 | `__m_in_batch` is set in `__init__` and never read or written again (name-mangled, so no other class can use it) -> delete the line.

Round 4: no new findings.

## 10. FUNC

- [x] (db6c8c74) FUNC-01 | should | src/dsp_graph/audio_tap_fan_out/audio_tap_fan_out.py:75 | `m_is_armed` reads like a query but also fixes `__m_block_sinks` and the armed mask that `m_offer` uses; any second caller changes who gets the running block -> split into an `m_begin_block` that returns the armed state (called by the pipeline) and a side-effect-free `m_is_armed`.
- [x] (c83de363) FUNC-02 | should | src/config/settings_schema_migrator/utils.py:350 | `Config_Upgrade_V4_Eq_Params` does three jobs (flatten the old default, move crowded frequencies, backfill slope lists), is named V4 but runs as the V6->V7 step, whose docstring (settings_schema_migrator.py:412) names only the flattening -> one function per job, name by the step, list all three in the docstring.
- [x] (c9f8b902) FUNC-03 | should | src/visualizer/spectrum_analyzer_service/spectrum_analyzer_service.py:158 | `m_analyze_into` returns 0 on failure and `__m_collect` (line 108) returns 0 for both "no new audio" and an exception, so a broken analyzer shows silence or "inactive" and nothing is logged, although `m_next_frame` says it raises -> raise on failure and keep 0 for "nothing".
- [x] (9144bf9f) FUNC-04 | should | frontend/webapp/src/workstation/eqPresetStore.ts:79 | `change()` returns '' both for success and for "skipped because busy" (also `saveAsPreset` without a state), so `deletePreset`/`setPresetHidden` report true and `submitName` closes the name field as if saved -> return a distinct result for "not sent".
- [x] (a8fdb8cf) FUNC-05 | should | src/config/tolerant_settings_loader/utils.py:112 | `Config_Merge_Eq_Presets` is about 85 lines with a nested helper and two jobs (merge own presets, take over the hidden list) -> one function for each, with `reject` at module level.

Round 2: no new findings.

Round 3: no new findings.

Round 4: no new findings.

## 11. CONFIG

- [x] (1c30676d) CONFIG-01 | must | frontend/webapp/src/workstation/eqGeometry.ts:4 | gain limit 18 again in eqView.ts:6 FULL_SCALE_DB, eqCanvas.ts:21 GRID_DB ends and PanelEq.vue:188 title "(-18 to +18)" (backend EqConstants.MAX_GAIN_DB) -> one EQ_MAX_DB in new constants/eqLimits.ts; derive the others and the text
- [x] (1c30676d) CONFIG-02 | must | frontend/webapp/src/workstation/eqMath.ts:57 | band limits 3/32 (also PanelEq.vue:125 title, AddNodeDropup.vue:32 text) and default 10 (PanelEq.vue:50) are loose copies -> MIN_BANDS, MAX_BANDS, DEFAULT_BANDS in constants/eqLimits.ts, texts built from them
- [x] (1c30676d) CONFIG-03 | must | frontend/webapp/src/workstation/eqMath.ts:90 | 20 and 20000 Hz repeated in eqMath.ts:54,90-91, eqView.ts:4-5 (SPAN 1000), eqCanvas.ts:52-53 -> EQ_MIN_HZ, EQ_MAX_HZ in constants/eqLimits.ts
- [x] (c83de363) CONFIG-04 | must | src/config/settings_schema_constants/settings_schema_constants.py:22 | 4.91 and 20000 copy EqConstants MIN_SPACING_HZ/MAX_FREQUENCY_HZ, again eqMath.ts:59; eq_constants.py:65 message hardcodes "4.9 Hz" -> config reads EqConstants (margin as a named constant), interpolate the message, FE constant in constants/eqLimits.ts
- [x] (c83de363) CONFIG-05 | should | frontend/webapp/src/workstation/eqMath.ts:45 | NAMED_BANDS repeats the 10-band defaults (EqConstants, pipelineDefaults.ts:110) and the 15-band list of eq_preset_catalog.py:19 -> one TS table in constants/eqLimits.ts used by pipelineDefaults; catalog list to EqConstants
- [x] (c83de363) CONFIG-06 | must | frontend/webapp/src/constants/eqPresetConstants.ts:22 | PRESET_NAME_MAX 40 copies MAX_TITLE_CHARS; OWN_ID_PATTERN "{1,40}" and message "1 to 40" (eq_preset_library_constants.py:16,56) repeat it -> add MAX_ID_CHARS and build pattern/message from it; serve the title limit in the presets GET or pin equality with a test
- [x] (1c30676d) CONFIG-07 | must | frontend/webapp/src/workstation/spectrumStream.ts:49 | packet version 1 inline (backend SpectrumStreamConstants.PACKET_VERSION) -> SPECTRUM_PACKET_VERSION constant
- [x] (1c30676d) CONFIG-08 | should | frontend/webapp/src/workstation/spectrumStream.ts:10 | fall step 1.2 dB / 33 ms is a hand-derived copy of FALL_DB_PER_S 35 and STREAM_RATE_HZ 30 -> FE SPECTRUM_FALL_DB_PER_S and rate constants, derive both
- [x] (1c30676d) CONFIG-09 | should | frontend/webapp/src/workstation/eqCanvas.ts:36 | canvas colours inline (lines 36-50, 88-91, 115-123), font repeated in spectrumLayer.ts:15, #8a96a8/#f5365c/#7789f2/#5e72e4 copy the .styl tokens, BEFORE_LABEL again -> workstation/eqTheme.ts (or read the CSS variables), used by both layers
- [x] (1c30676d) CONFIG-10 | should | frontend/webapp/src/components/panels/EqCanvas.vue:76 | handle limits 0.97/1.03 inline -> HANDLE_MIN_HZ_RATIO in eqView.ts beside HANDLE_OCTAVES
- [x] (1c30676d) CONFIG-11 | should | frontend/webapp/src/styles/ws-8-eq-faders.styl:21 | fader sizes 22px/11px/16px/3px/2px repeated across the vendor rules (lines 21-82) -> Stylus variables at the top of the file; #121620 (ws-9-eq-presets.styl:9, ws-2 383) -> a --surface token

Round 2:

- [x] (275b52e1) CONFIG-12 | should | frontend/webapp/src/constants/clarifications.ts:379 | the help text added in round 1 types "At -18 dB the band is removed", a new loose copy of the gain limit (CONFIG-01 derived the other texts) -> build it from EQ_MAX_DB in constants/eqLimits.ts

Round 3: no new findings.

Round 4: no new findings.
