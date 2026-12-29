# M14 Visual EQ: research findings and design

Date: 2026-12-22. Branch: `feature/M-14-M-15-visual_graphic_eq` (from `dev` `03ec4c0`).
Status: history, built by [`m14_visual_eq_plan.md`](./m14_visual_eq_plan.md). It was the design with the maintainer's decisions of 2026-12-22: Section 1 and the "Today" column of section 6 are the state before M14.
signatures or tasks.

## 1. What existed before M14

| Part | State |
|---|---|
| Mockup (`design/mockup_legacy/`) | Popup with band count (7/10/15 or 3-32), curve type, frequency and gain locks, canvas with draggable points on a 20 Hz-20 kHz log axis, one fader per band, animated spectrum behind it |
| Webapp (`RaPanelEq.vue`, `RaEqCanvas.vue`, `eqCanvas.ts`) | Faithful port of the mockup. The spectrum is simulated, not real audio |
| Backend | Node `eq` ("Graphic EQ") is a passthrough stub. Settings already store `bandCount`, `frequencies`, `gains`, `curveType`, `lockHorizontal`, `lockVertical`, `outGain` |
| Reusable DSP (`src/dsp_math`) | `BiquadSosCascade` (float64), `ParametricCrossfader`, `LatestValueSlot`, `BiquadDesigner`, `FftEngine` |

The mockup defines how the EQ looks, but not what it does to the sound: its curve is a line drawn through points,
and its "LP" / "HP" tags have no behaviour behind them.

## 2. Findings that shaped the design

1. **One filter per point does not follow the curve.** Neighbouring filters add up: the sound misses the drawn
   line by 4 to 8 dB (10 bands, measured).
2. **The filter formula in the spec is inaccurate at the top.** RBJ (`DSP_SPECIFICATION.md` section 8) is off by
   2.5 / 6.2 / 6.5 dB at 10 / 16 / 20 kHz (+12 dB, Q 1.41, 48 kHz).
3. **The stored default curve is strong** (-14 dB at 31 Hz to +6 dB at 4 kHz). It is silent only because the node is
   a stub.
4. **Dragging is not sent to the backend** (from reading the code, not run). Live preview listens for `input` and
   `change` events, which canvas dragging and the band-count chips do not fire. Fader moves use a 50 ms debounce,
   so nothing is heard until the fader pauses.
5. **Parameter changes run on the audio worker thread.** Fitting the filters takes 0.6 ms (10 bands) to 2.8 ms
   (31 bands), and a 64-sample block lasts 1.33 ms, so the fit cannot run there.

## 3. Decisions

| Topic | Decision |
|---|---|
| Curve | The drawn curve is the target; the actual response is shown too |
| Gain range | ±18 dB |
| Extremes | Only the bottom cuts: first point = HP, last point = LP, any other = CUT (that band). The top is a plain +18 dB boost |
| Curve types (Advanced) | All of them available, including draggable tangent handles, B-spline, polyline and circular arcs |
| Default | Flat |
| 7 / 10 / 15 bands | The spec's frequency lists |
| Live spectrum (M15) | Leave room for it; do not implement or plan it now |

Assumptions made to fill gaps, open to change:

- Basic mode, and a new EQ in Advanced mode, use the monotone spline.
- Tangent handles start at the monotone spline's slopes.
- Saved gains still equal to the old default are reset to flat.
- Custom band counts are spaced evenly (log) from 20 Hz to 20 kHz, as the spec says.

## 4. Design

### 4.1 Core idea

```
points -> target curve -> fit filter gains -> biquad coefficients -> audio
points at the bottom ----> cut filters ----/            |
                                                        +-> actual response -> second line in the popup
```

The user edits points. The line through them is what they ask for; the backend finds the filter settings that
best produce it, and the popup shows the actual response as a second, thinner line.

Rejected: one filter per point (4 to 8 dB off); a parametric EQ showing only the computed response (no longer the
mockup's draw-the-curve editor). Possible later: a minimum-phase FIR "exact" mode (0.2 dB at 4096 taps, no added
latency, but more CPU, another crossfade path and a FIR engine in the Rust port).

### 4.2 Curve types

The curve type changes only the target. Filters, cuts and the actual-response line work the same for all.

| Curve type | Shape | Through the points |
|---|---|---|
| Monotone spline (default) | Smooth, never overshoots | Yes |
| Catmull-Rom ("Cubic Bezier" in the mockup; rename) | Smooth, may overshoot | Yes |
| B-spline | Smoothest | No, it rounds them off |
| Polyline | Straight segments | Yes |
| Circular arcs | Circle pieces joined without corners | Yes |
| Tangent handles | Smooth; the user sets the slope at each point | Yes |

- **Tangent handles:** each point has one slope, shown as two opposite handles. This adds one stored value per
  point (dB per octave). Because the curve stays a function of frequency, no handle position can make it invalid.
- **Circular arcs:** a circle needs a fixed ratio between the axes, taken as 18 dB per octave (about how the popup
  looks). Two arcs that would have to climb steeply turn back on themselves, which is not playable. Segments steeper
  than 9 dB per octave are therefore drawn on a taller scale (twice their steepest slope) and look like stretched
  circles. With this rule none of about 49,000 random test segments turned back.
- The browser draws the target and the backend fits it, so each type needs the same definition on both sides, held
  together by shared test points.

### 4.3 Filters

- One second-order section per band: matched peaking filters (Vicanek) for the inner bands, shelves for the two
  end bands. Same runtime cost as RBJ. Error against the analog shape at 10 / 16 / 20 kHz: 0.4 / 0.3 / 0.7 dB.
- Q is derived from the spacing to the neighbouring bands, about 0.7 times the "one band wide" value. Not user-set.
- Float64 coefficients and state (float32 reaches only -64 dB accuracy at 31 Hz).
- Zero added latency. 32 sections cost about 18 us per 64-sample block (about 1.4 % of the budget).

Worst error from the drawn curve, 20 Hz-20 kHz, 10 bands, matched filters with RBJ end shelves (measured):

| Q | old default curve | all +12 dB | alternating +12 / -12 |
|---|---|---|---|
| 0.71 | 0.74 dB | 0.32 dB | 6.8 dB |
| **1.00** | 1.03 dB | 0.47 dB | 3.2 dB |
| 1.41 | 1.34 dB | 1.35 dB | 2.9 dB |

A sharp zigzag cannot be followed by one filter per band. The second line shows this; no hidden filters are added.

### 4.4 Cuts: removing bands

A point dragged to the bottom (-18 dB) stops being a gain and removes its band. A band reaches halfway (on the log
axis) to each neighbour.

| Point at the bottom | Tag | Removes | Filter |
|---|---|---|---|
| First | HP | Everything below its band's upper edge | 8th-order Butterworth high-pass (4 sections) |
| Last | LP | Everything above its band's lower edge | 8th-order Butterworth low-pass (4 sections) |
| Any other | CUT | Its band | 4th-order Butterworth band-stop (4 sections) |

As built, removed points use elliptic filters instead of Butterworth (`BiquadDesigner`, see the implementation plan), so the filters above and the figures measured below are those of the proposal.

- Neighbouring removed bands merge into one wider cut, which is deep throughout.
- Measured: an edge cut is 48 dB down one octave past the corner. A single removed octave band is complete at its
  centre, 42 dB down 10 % to either side, about 16 dB down 20-25 % to either side and 3 dB down at its edges; the
  neighbouring points are untouched. A higher order makes the hole squarer (6th order: 24 dB at 20-25 %). The order
  is worth choosing by ear.
- Removed points are left out of the target line and the fit, so their neighbours do not bend towards -18. The
  popup shades the removed region, keeps the point at the bottom, and the actual line shows the cut.
- At most 32 gain sections plus 64 cut sections, allocated once. IIR cuts add no latency.

### 4.5 Fitting

Weighted least squares on a logarithmic frequency grid, using the measured overlap between bands, repeated a few
times (the method of Välimäki and Liski, rebuilt numerically because our bands can be anywhere). Removed regions
are ignored. Internal filter gains may exceed the point gains and are limited to about ±24 dB. `outGain` is applied
after the filters and is not part of the fit.

### 4.6 Changing settings while audio runs

- The audio worker only records the new settings. The fit runs on a separate thread that always takes the newest
  ones and hands finished coefficients back without locks.
- The audio thread crossfades from the old filter bank to the new one over about 20 ms, carrying the filter state
  over. This also covers adding or removing a cut and changing band count, preset or curve type, and no coefficient
  maths runs on the audio thread.
- Fallback if this clicks on low bands: smooth frequency, Q and gain and update coefficients every 32 samples, as
  the high-pass node does. Click level has not been measured for either.
- Offline rendering and golden tests need the fit to be able to run synchronously.

### 4.7 Popup

The layout stays as in the mockup.

- Send changes while dragging, throttled to about every 40 ms.
- Faders and canvas range ±18 dB; HP / LP / CUT tags as above.
- Add the actual-response line; points stay on the target line. The browser draws the target at once; the backend's
  reply supplies the actual line, so the filter formulas exist only in `src/dsp_math`.
- Curve selector with the six types (Advanced mode); handles appear only for "Tangent handles".
- Add an output gain control (stored today, not shown).

### 4.8 Room for the live spectrum (M15)

Nothing here is built or planned now. The EQ design only leaves these open:

- The analyzer reads the EQ's input through the existing tap interface, off the audio thread. The after-EQ spectrum
  is that spectrum plus the actual response in dB, so one tap gives both.
- Its data uses the telemetry stream's reserved `rta` field.
- The canvas is layered on one log-frequency axis: spectrum, target line, actual line, points. The simulated bars
  are hidden until real data exists.
- For M15 to settle: a 2048-point FFT has 23 Hz bins, coarse below 200 Hz; and the level formula in
  `DSP_SPECIFICATION.md` section 9 does not compensate the window (about 12 dB low for a full-scale sine).

## 5. Base branch

Decided: the EQ is built on `dev` as it is now and does not depend on M16 (AI denoise). M16 also changes the
settings schema, `ParametricCrossfader` and the default chain order around `eq`, so a merge conflict is possible
there and is resolved when the branches meet.

## 6. Spec and UI changes this implies

| Item | Today | New |
|---|---|---|
| Filter formula (spec) | RBJ | Matched peaking, shelves at the ends |
| Cuts (spec) | None | HP / LP / CUT as in 4.4 |
| Curve types (spec, UI) | Four, partly different in spec and UI | Six, one definition each |
| Gain range (UI) | ±15 dB | ±18 dB |
| Band frequencies (UI) | Even log spacing 31.25 Hz-16 kHz | Spec lists; custom counts 20 Hz-20 kHz |
| Default gains (settings) | Close-mic curve | Flat (the curve stays as the "close mic" preset) |
| Drawn line vs. gain used for the spectrum (UI) | Different formulas for two types | One definition |

Existing presets go no lower than -15 dB, so none of them triggers a cut.

## 7. Limits of this research

- Error figures come from throwaway scripts on one machine against the analog filter shape. No listening tests.
- Click behaviour during dragging is not measured.
- The custom-band Q rule was tested on evenly spaced layouts, not very uneven ones.
- Matched **shelf** filters (Vicanek's second note) were downloaded but not read; end bands were tested with RBJ
  shelves.
- Vocal frequency guidance (mud 200-500 Hz, presence 1.5-5 kHz, sibilance 5-10 kHz) is vendor advice, not peer
  reviewed.
- A tracked dossier in `docs/dsp_research/` is still required before any plan can be approved.

## 8. Main sources

| Source | Read |
|---|---|
| Välimäki, Reiss, "All about audio equalization", Appl. Sci. 2016. https://doi.org/10.3390/app6050129 | Relevant section |
| Välimäki, Liski, "Accurate cascade graphic equalizer", IEEE SPL 2017. https://doi.org/10.1109/LSP.2016.2645280 | Abstract; method as restated in the next row |
| Rämö, Välimäki et al., "Neurally controlled graphic equalizer", IEEE/ACM TASLP 2019. https://doi.org/10.1109/TASLP.2019.2935809 | Relevant sections |
| Rämö, Liski, Välimäki, "Third-octave and Bark graphic-equalizer design", Appl. Sci. 2020. https://doi.org/10.3390/app10041222 | Method sections |
| Vicanek, "Matched second order digital filters", 2016 (not peer reviewed). https://www.vicanek.de/articles/BiquadFits.pdf | Read; formulas re-checked numerically |
| Wishnick, "Time-varying filters for musical applications", DAFx-14. https://dafx14.fau.de/papers/dafx14_aaron_wishnick_time_varying_filters_for_.pdf | Read |
| Bristow-Johnson, Audio EQ Cookbook, W3C. https://www.w3.org/TR/audio-eq-cookbook/ | Relevant sections |
| Bolton, "Biarc curves", Computer-Aided Design 7(2), 1975. https://doi.org/10.1016/0010-4485(75)90086-X | Not read; citation confirmed through secondary indexes |
| Fritsch, Carlson, "Monotone piecewise cubic interpolation", SIAM J. Numer. Anal. 17(2), 1980. https://doi.org/10.1137/0717021 | Not read; citation confirmed through secondary indexes |

The full source list and formulas are in the local research store,
`agent_memory/artifacts/dossiers/m14_visual_eq/` (untracked).
