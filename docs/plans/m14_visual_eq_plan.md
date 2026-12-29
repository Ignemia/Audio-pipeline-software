# M14 Task 14-001: Visual Equalizer, test-first implementation plan

> **Status: implemented; this plan is history.** The current behaviour is in `DSP_SPECIFICATION.md` section 8, and the settings schema has moved on since (`SettingsSchemaConstants.CURRENT_SCHEMA_VERSION`).

## Context
`eq` is a passthrough stub; its popup (from the mockup) only draws a line. This builds the DSP and wires the popup,
per your decisions: drawn curve = target with the real response shown, ±18 dB, only the bottom cuts (HP / LP / CUT),
six curve types in Advanced mode, flat default, spec band lists, M15 spectrum left room only.
You asked for tests written from the spec first, then test-driven implementation.

Worktree `Audio pipeline software-eq`, branch `feature/M-14-M-15-visual_graphic_eq` (from `dev` 03ec4c0).
I build it myself; no worker agents.

## Test-first rules
1. **Spec before tests.** The requirements below go into `DSP_SPECIFICATION.md` section 8 and
   `GUI_SPECIFICATION.md` section 4, replacing the old RBJ / four-curve text. Each test names its requirement.
2. **Contracts before tests.** Empty classes with the signatures below that return a fail state, so tests import,
   type-check (the commit hook needs that) and fail on their assertions.
3. **Expected values never come from the code.** They come from the requirement, from a reference computed in the
   test (textbook formula, SciPy), or from measuring audio that went through the public node interface.
4. **All tests are written and seen failing before any implementation.** Then I stop for your review of them.
5. **Implementation is red, green, refactor**, one group at a time.
6. **A test or threshold changes only if it contradicts the spec, and only after I ask you.**
7. Golden vectors capture output by nature, so they are regression guards recorded last, not spec tests.

## Requirements (what the tests check)
| Id | Requirement |
|---|---|
| R1 | All points 0 dB and output gain 0: output is bit-identical to input |
| R2 | The reported actual response matches the measured one within 0.1 dB (above -40 dB) |
| R3 | 7 to 32 bands: measured response within 1.2 dB of the drawn curve, 20 Hz-20 kHz (0.75 dB for a gentle ±4 dB curve); 3 to 6 bands: 2 dB |
| R4 | A single +12 dB point from 125 Hz to 16 kHz reads +12 ±1 dB at its frequency |
| R5 | Gain ±18 dB, 3 to 32 bands, output gain ±18 dB; anything else is rejected |
| R6 | A point at +18 is a plain boost |
| R7 | A point at -18 removes its band (halfway to each neighbour): every frequency in it at least 48 dB down. First reaches 0 Hz, last reaches Nyquist. Guaranteed for bands at least 1/6 octave apart |
| R8 | A removal leaves kept points within the R3 tolerance of their set gain |
| R9 | Neighbouring removals form one region with no gap; all points removed is silence |
| R10 | Every curve type except B-spline passes through its points; all are flat beyond the end points and single-valued; monotone spline never overshoots; polyline is straight on the log axis; arcs have no corner and never double back; handle curve has the chosen slope |
| R11 | Basic mode uses the monotone spline whatever is stored |
| R12 | A change during audio gives no click (no sample step above 1.5 times the steady maximum), settles within 60 ms, designs no filter on the audio thread, and adds no latency |
| R13 | An inconsistent update (list lengths, frequencies not rising, under 4.9 Hz apart) is rejected and changes nothing |
| R14 | Default is flat; saved gains equal to the old default are flattened once; edited curves are kept |
| R15 | 7 / 10 / 15 bands use the spec lists; other counts are log-spaced 20 Hz-20 kHz |
| R16 | The A/B audition copy sounds the same as the live node |
| U1 | ±18 range; tags HP (first at bottom), LP (last), CUT (others); none at the top |
| U2 | Popup band lists as R15 |
| U3 | While dragging, updates go out at most every 40 ms and the final position is always sent |
| U4 | Both lines come from the backend, removed regions shaded, handles only in handle mode, no fake spectrum |

R3, R4 and R7 limits were checked as achievable with throwaway prototypes during planning.

## Changes from the proposal (veto any)
1. **Removal uses elliptic filters, not Butterworth.** Butterworth is only 3 dB down at a removed band's edges.
   Elliptic meets R7 (3 to 9 sections per region) at the cost of more phase shift near the edges.
2. **The browser computes no curves.** The backend returns target and actual lines, so each curve type exists once.
3. **Settings schema becomes version 7**, skipping M16's 5 and 6.

## Contracts (one class per directory; every method returns a value)
- `dsp_core`: `IResponseCurveNode.m_get_response_curve() -> ServiceResult[dict]`.
- `dsp_math`: `SosResponseEvaluator.s_MagnitudeDb` (moved from `HighPassSosDesigner`); `EqSectionDesigner`
  `s_WriteMatchedBell / s_WriteLowShelf / s_WriteHighShelf(center_hz, gain_db, quality, sample_rate, row) -> bool`;
  `BiquadDesigner.s_EllipticSos(kind, pass_hz, stop_hz, ripple_db, attenuation_db, sample_rate) -> ndarray` with
  `FilterKind.BANDSTOP`; `CurveKnots` (dataclass);
  `ICurveInterpolator.m_evaluate(knots, query_x) -> ndarray` with six implementations (monotone, Catmull-Rom,
  B-spline, polyline, circular arc, handle spline) and `CurveInterpolatorFactory.s_Create`;
  `EqGainFitter.s_Fit(kinds, centers_hz, qualities, grid_hz, target_db, weights, sample_rate) -> ndarray`;
  enums `CurveType`, `EqSectionKind`.
- `dsp_nodes/eq`: `EqConstants`, `EqParamKeys` (`bandCount`, `frequencies`, `gains`, `curveType`, `slopes`,
  `slopeManual`, `lockHorizontal`, `lockVertical`, `outGain`), `EqTelemetryKeys`, `EqParameterConfig`
  (`m_parse`, `m_store`, `m_check_consistency`, `m_snapshot_params`, `m_reset_defaults`, `m_get_settings`),
  `EqSettings` and `EqDesign` (dataclasses), `EqBandLayout` (`s_Qualities`, `s_SectionKinds`, `s_BandEdges`,
  `s_RemovedRanges`), `EqDesigner.s_Design(settings, sample_rate) -> ServiceResult[EqDesign]`, `EqDesignSlot`,
  `EqRemovalDesigner` (filters of removed bands), `EqResponseReporter` (keeps the newest report),
  `EqDesignWorker` (`WorkerThread`, newest request only; without a thread the caller designs), `EqFilterBank` (two cascades, 20 ms warm-up and 20 ms crossfade),
  `EqPresetCatalog`, `EqNode(AudioNode, IAsyncWorkerNode, IResponseCurveNode)`; CLI entry in the package.
- Host: node state gains `response` (no new route); EQ value domains, flat defaults, V7 migration; `eq` flips to
  implemented in the catalog.
- Webapp: pure modules `eqMath.ts`, `eqGeometry.ts`, `eqThrottle.ts`; `eqCanvas.ts` (440 lines) is split.

## Algorithms
- 200-point log grid; curves in dB over log2 Hz. Monotone = SciPy PCHIP; arcs = biarcs at
  `max(18, 2 × steepest slope)` dB per octave.
- Vicanek matched bells; RBJ shelves on the end bands; `Q = 0.6 · 2^(s/2) / (2^s − 1)` (`s` = octave spacing, `BELL_Q_SCALE`; below 7 bands `FEW_BELL_Q_SCALE` = 0.5).
- Gain fit: ridge least squares on the +12 dB band responses, 4 passes, ±24 dB limit, removed regions ignored.
- Removal: elliptic (0.1 dB ripple, 48 dB), passband edges at the kept neighbours, stop edges halfway.
- Design runs on the EQ worker thread while audio runs, in place when stopped; audition copies read the live
  node's design.

## Order of work
Each phase ends with a green commit hook and signed commits (code, docs and docs deck separately).

| Phase | Work |
|---|---|
| P0 | Note this instruction in `agent_memory`; `npm ci` in the worktree; write requirements into the specs; research dossier `docs/dsp_research/graphic_eq_and_rta.md`; plan file and deck plan `m14.json` |
| P1 | Contract skeletons; add M14 to `MilestonePlanLoader.IMPLEMENTED` so signatures are checked |
| P2 | All tests, each failing on its assertion; update old tests that expect `eq` to be locked. **Stop for your review** |
| G1 | Filters and response evaluation |
| G2 | Curve types |
| G3 | Layout, fit, removal, design |
| G4 | Node, worker, crossfade (R1, R2, R12, R13, R16) |
| G5 | Settings, API, catalog (R5, R11, R14) |
| G6 | Popup (U1-U4); rebuild committed `dist` |
| F | Golden vectors (`--append`), docs sync, full gate, end-to-end, code review, push |

Test files: `tests/test_dsp_math/`, `tests/test_dsp/test_eq_*.py`, `tests/test_config/`, `tests/test_api/`, smoke,
integration and batch-contract rows; `frontend/webapp/tests/*.test.ts` with Node's built-in runner (no new library;
new `test` script).

## Verification
1. `ruff check .`, `pyrefly check --enabled-ignores pyre .`, `pytest tests/architecture/ -q`, `pytest -q`,
   `py tools/docs_extractor/__init__.py --verify`, frontend `check:standards`, `typecheck`, `test`, `build`.
2. CLI on `tests/samples/speaker_1_clean_48k.wav` with a removal and a boost; compare spectra.
3. Run the app from the EQ worktree: temporary `SIMPLY_VOICE_CONFIG_DIR`, `main.py -w 8791 -hl --test-env`;
   PUT/GET `/api/nodes/eq`, open the popup, screenshot (covers U4).
4. You drag and listen (new manual test case).

## Safety and delivery
- Your M16 app on :8765 is not touched. The EQ build never gets your real settings (version 6). A second instance
  opens your microphone, so I ask before starting it; I also ask before the full suite if training is running.
- At the end I push and open the prefilled pull request to `dev` (`gh` is missing; you press Create).
- Out of scope: any M15 analyzer code.

## Sources
Vicanek 2016 (not peer reviewed) `vicanek.de/articles/BiquadFits.pdf`; RBJ Cookbook `w3.org/TR/audio-eq-cookbook`;
Välimäki & Reiss 2016 `doi.org/10.3390/app6050129`; Välimäki & Liski 2017 `doi.org/10.1109/LSP.2016.2645280`
(abstract; method via `doi.org/10.1109/TASLP.2019.2935809`); Bolton 1975 `doi.org/10.1016/0010-4485(75)90086-X`
and Fritsch & Carlson 1980 `doi.org/10.1137/0717021` (not read). Elliptic design: SciPy `ellipord` / `ellip`; a
literature source is added to the dossier in P0.

## Implementation notes

### Settings (schema 7)
- New saves start flat: 10 spec bands, `pchip`, one `slopes` and `slopeManual` entry per point.
- Migration from schema 4 (and M16's 5 and 6): gains still equal to the old factory curve become flat and the
  curve type `pchip` (unless a preset is selected); any edited curve is kept and only gains the two handle lists.
- The loader bounds `bandCount` (3-32) and `outGain` (±18 dB); list contents are checked by the node.
- Tests: `tests/test_config/test_eq_settings.py` (unit).

### Availability and API
- The catalog registers `eq` as implemented (`EqNode`), so it is selectable in the implemented-only environment.
- Node state from `GET`/`PUT /api/nodes/eq` carries `response` (DSP_SPECIFICATION 8.6); other nodes do not.
- Tests: `tests/test_dsp/test_eq_availability.py` (unit). `tests/test_api/test_eq_api.py` needs a server and is
  left for the full test pass.

### Popup rules (pure modules)
- `eqMath.bandFrequencies` (named 7/10/15 lists, else log-spaced, 0.01 Hz), `eqGeometry.snapGain` / `gainTag`,
  `eqThrottle.createThrottle` (at most one send per interval, last value never lost, `flush` on release).
- Tests: `frontend/webapp/tests/eq.test.ts`, run with `npm --workspace=webapp run test`.

- `eqMath.bandLists` / `clampBandFrequency` and `workstation/eqView.ts` (plot mapping, backend
  response parsing, handle slopes) keep the lists sent to the backend consistent (EQ-R13) and compute no curve.
  A handle without a chosen slope is drawn with the slope of the backend line. Tests: `tests/eqView.test.ts`.
- `constants/eqLimits.ts` (limits and band lists), `constants/eqCurveTypes.ts`, `workstation/eqTheme.ts` (plot colours) and
  `workstation/eqPlotNotice.ts` (the line that says why the curve or the spectrum is missing).

### Code review (2026-12-23)
- Whole branch against `dev`: 8 important and 7 minor findings, all handled. Behaviour fixes have tests in
  `tests/test_dsp/test_eq_transitions.py`, `test_eq_design_edges.py`, `tests/test_config/test_eq_settings.py`,
  `tests/test_dsp_cli/test_settings_and_arguments.py` and `frontend/webapp/tests/eqView.test.ts`.
- Kept as designed: presets set the band frequencies too (`GUI_SPECIFICATION.md` section 4).
