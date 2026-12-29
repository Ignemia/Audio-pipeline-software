# M15 Task 15-001: Live spectrum behind the equalizer curve

Version 1.1, 2026-12-23. Status: **implemented** (approved 2026-12-23). Branch `feature/M-14-M-15-visual_graphic_eq_REBASE_01`.
Research: [`realtime_spectrum.md`](../dsp_research/realtime_spectrum.md).

## What you get
While the equalizer popup is open, your real voice moves behind the curve. Nothing is simulated, and with the popup
closed nothing is computed. The popup header gets two small buttons:
- **Spectrum** (on by default) shows or hides it.
- **View A/B** (on by default) shows the voice before the equalizer as a thin gray line and after it as a cyan area.
  Off, only the cyan area stays.

Both choices are remembered in the browser.

## Decided by the user
Bands 1/6 octave wide. "View A/B" as a small toggle in the header. Spectrum on by default.
Assumed: View A/B is also on at first, and off means "after only".

## Changes from the old spec (veto any)
1. **Two FFT lengths** (8192 low, 2048 high, blended from 1.1 to 2.3 kHz): 2048 alone merges the harmonics of a low voice.
2. **Correct levels:** the old formula shows a full-scale tone at -12 dB.
3. **Falls 35 dB/s instead of 60:** calmer on speech, about the speed of a sound level meter set to "Fast".
4. **"After" is measured**, not computed from the curve, so bypass and curve changes show as they really happen.
5. **An own stream** `GET /api/spectrum/stream` that runs the analyzer only while someone watches. The `rta` field of
   the telemetry stream stays `null`.

## Which signal (answered: the full chain was built)
The spectrum shows the **full chain** that feeds your output (recommended). The popup itself lets you hear the
microphone through the equalizer alone, so a closed gate can empty the picture while you still hear room noise.
Showing what you hear instead needs a tap in the listening path, and does not show what others receive.
"After" is the output of the equalizer; the limiter and compressor come later.

## Requirements
| Id | Requirement |
|---|---|
| RTA-R1 | A full-scale sine from 40 Hz to 18 kHz reads 0 ±0.5 dB, in the band holding its frequency or the next one |
| RTA-R2 | Harmonics 1 to 3 of a 100 Hz voice show dips of at least 20 dB between them |
| RTA-R3 | Pink noise is flat within 1.5 dB from 200 Hz to 18 kHz (30 s average) |
| RTA-R4 | Levels rise at once and fall 35 ±2 dB/s |
| RTA-R5 | A +12 dB point shows after minus before = 12 ±1 dB at its band; a removed band is at least 40 dB down |
| RTA-R6 | A bypassed equalizer shows both sides equal; an equalizer outside the chain reports inactive |
| RTA-R7 | The audio thread only copies: no allocation, lock or FFT, and nothing at all without a viewer |
| RTA-R8 | Works at 8 to 192 kHz; bands reaching above half the rate are absent |
| RTA-R9 | The debug capture and the analyzer work at the same time; a failing listener harms neither the other nor the audio |
| RTA-R10 | Silence, a stopped engine or a lost connection makes the picture fall to nothing, never freeze |
| RTA-R11 | Before and after end at the same sample: a flat gain shows exactly, within 0.1 dB |
| RTA-R12 | No visible join: on speech the step from 1 to 2.5 kHz is at most 1.5 dB above that of a typical band pair |
| RTA-U1 | Same dB per pixel as the curve: -51 to -8 dBFS bottom to top, behind grid labels, lines and points; values outside are cut only when drawn. The level after the equalizer is drawn without the output gain, so a point below 0 dB always shows as a drop |
| RTA-U2 | "Spectrum" button in the header; off closes the stream |
| RTA-U3 | "View A/B" button in the header; disabled while Spectrum is off |
| RTA-U4 | Dragging a point stays smooth: own canvas layer, at most 30 pictures a second |

## Classes
| Class | Place | Job |
|---|---|---|
| `BandPowerAnalyzer` | `dsp_math` | One FFT length: samples to band powers |
| `BlendedBandAnalyzer` | `dsp_math` | Joins the long and the short length into levels |
| `DecayBallistics` | `dsp_math` | Instant rise, limited fall, for all bands at once |
| `AudioTapFanOut` | `dsp_graph` | One tap for several listeners, owned by the pipeline (`m_add_tap_sink`, `m_remove_tap_sink` replace `m_set_tap_sink`) |
| `SpectrumTap` | `visualizer` | Two ring buffers, armed only with a viewer |
| `SpectrumAnalyzerService` | `visualizer` | Reads the tap, analyses both sides, returns a `SpectrumFrame` |
| `SpectrumFrame`, `SpectrumConstants`, `ISpectrumSource` | `visualizer` | Data, numbers, and what the stream needs |
| `ISpectrumAudioReader` | `visualizer` | What the analyzer needs from the tap; `SpectrumTap` implements it |
| `SpectrumStreamService`, `SpectrumStreamConstants` | `api` | 30 Hz publisher, `SsePacketSerializer.s_SpectrumFrame` |
| `BaseSseStreamService`, `SseStreamConstants` | `api` | Headers, timing and queue size shared by all streams |
| `SpectrumBootstrapper` | `app` | Wires it all |

Webapp: `spectrumStream.ts` (connection, outside the components, because the panel is rebuilt on every preset change),
`spectrumLayer.ts` (mapping and drawing), `spectrumPrefs.ts` (remembered choices), `eqPlotNotice.ts` (why the picture is missing), a second canvas in `RaEqCanvas.vue`,
the two buttons in `RaEqSpectrumSwitches.vue` (built in `RaNodeModal.vue`).

## Rules that keep it correct
- **Before** is the block offered just before `eq` in the same pass. No lookup in the graph, always aligned, safe while rewiring.
- **Fan-out:** the set of armed listeners is fixed at the start of a block, or a debug capture armed mid-block would
  start without `raw`. Each listener has its own `try`.
- **Ring buffers** drop the newest data when full. The reader takes equal amounts from both, keeps its own history, and
  flushes both after an overrun, a rate change or a start. `m_reset` is never called while armed.
- **Start and stop:** one lock around viewer count and thread, never taken by the thread; the old thread is joined before
  a new one starts.
- **Messages:** `{"v":1,"seq":n,"active":true,"freqs_hz":[...],"before_db":[...],"after_db":[...]}`. Frequencies are in
  every message, since a slow or second viewer would miss a single one. Both sides are always sent. Messages continue
  while inactive, so a closed popup is noticed at once.
- **Stale after** the longer of 0.25 s and two blocks: a block can last 1 s at 8 kHz.
- **Canvas:** the equalizer clears its background instead of painting it, or it would hide the layer.
- **Launcher (done):** it had 497 of 500 lines (500 on the M-16 branch), so `__m_device_facts` moved to a `utils.py` first.

## Order of work (test first, as for M14)
| Step | Work |
|---|---|
| S0 | Requirements into `DSP_SPECIFICATION.md`, `GUI_SPECIFICATION.md`, `ARCHITECTURE.md`, `POC_DEVELOPMENT_PLAN.md` |
| S1 | Band levels, blend, fall (R1-R4, R8, R12) |
| S2 | Fan-out, tap, analyzer service (R5-R7, R9-R11) |
| S3 | Stream, route, launcher |
| S4 | Webapp (U1-U4), rebuild, screenshots, also at the smallest window |
| S5 | Docs, deck, code review, commits (code, docs and deck apart) |

While your training ran I used unit tests only. Integration, smoke, API and audio-device tests for M14 and M15 wait until
it ends. CI runs the webapp tests (`npm --prefix frontend test` in `.github/workflows/tests.yml`).

## Risks
- **Audio dropouts:** the analyzer shares Python's lock with the audio thread. It should need at most 4 % of one core, but the
  first comparison was inconclusive on a busy computer. It is repeated in the real engine on an idle one before the
  merge; if audio suffers, the rate drops to 20 Hz.
  **Measured 2026-12-24** with the real audio load and the spectrum viewer open: median +0.2 ms per 10.7 ms block, deadline
  misses 45 against 29 in 16 runs of 9 s, no under- or overruns. This was **not** on an idle computer; that comparison is
  still open ([`BACKLOG.md`](../../BACKLOG.md)).
- **Header width:** the two buttons may not fit at the smallest window. Then they move to the bar above the curve.
- **35 dB/s** is a compromise chosen from measurements. You judge it by eye; it is one constant.
- **Merging:** M14 and M-16 already conflict without M15 (settings, golden vectors, specs). M15 adds small overlaps in the
  launcher and the pipeline.
