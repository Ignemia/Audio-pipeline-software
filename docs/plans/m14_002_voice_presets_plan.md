# M14 Task 14-002: Voice Presets for the Equalizer

Version 1.1, 2026-12-24. Status: **approved and built 2026-12-24**. Research: [`eq_voice_presets.md`](../dsp_research/eq_voice_presets.md).

## What you get
- **Preset list:** Flat, Radio Host, Voice Clarity, ASMR, Balanced, General Boost, Dynamic Voice, Less Nasal, For
  Extreme Voices, Walkie Talkie, then your own.
- **Pitch button**, labelled "Pitch configuration", next to the list: Low / General / High for Radio Host, Voice Clarity and ASMR; Very deep / Very high for
  "For Extreme Voices". It is hidden for the others.
- **Custom:** changing a point, frequency, handle, curve type or band count switches the list to "Custom". Output gain
  and the locks do not.
- **Save as preset:** Custom shows a Save button that asks for a name. Own presets can be renamed and deleted.
- **Hide:** every preset except Flat can be hidden. Advanced mode lists the hidden ones with a "Show again" button.

## Curves (dB; "cut" removes the band)
| Preset | Pitch | 25 | 40 | 63 | 100 | 160 | 250 | 400 | 630 | 1k | 1.6k | 2.5k | 4k | 6.3k | 10k | 16k |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Radio Host | General | cut | -12 | -4 | +2 | +2.5 | -1 | -2.5 | -1.5 | 0 | +0.5 | +1.5 | +2.5 | +1.5 | +1 | 0 |
| Radio Host | Low | cut | -12 | -3 | +1.5 | +0.5 | -2.5 | -3 | -1.5 | 0 | +1 | +2.5 | +3 | +2 | +1 | 0 |
| Radio Host | High | cut | cut | -12 | -5 | +1 | +2.5 | -1 | -2 | -1 | 0 | +1 | +1.5 | 0 | +0.5 | 0 |
| ASMR | General | cut | -12 | -6 | -2.5 | 0 | 0 | -1.5 | -1 | 0 | +0.5 | +1 | +1.5 | +1 | +1 | +1 |
| ASMR | Low | cut | -12 | -6 | -3 | -1.5 | -1.5 | -2 | -1 | 0 | +1 | +1.5 | +2 | +1.5 | +1 | +1 |
| ASMR | High | cut | cut | -10 | -4 | +1 | +1.5 | 0 | -1 | 0 | +0.5 | +1 | +1 | -1 | +1 | +1 |
| Voice Clarity | General | cut | -12 | -6 | -2 | -1 | -2 | -2.5 | -1 | +0.5 | +1.5 | +2.5 | +3 | +1 | +0.5 | 0 |
| Voice Clarity | Low | cut | -12 | -5 | -2 | -2.5 | -3.5 | -3 | -1 | +0.5 | +2 | +3 | +3 | +1.5 | +0.5 | 0 |
| Voice Clarity | High | cut | cut | -12 | -6 | -1 | -1 | -2.5 | -2 | 0 | +1 | +2 | +1.5 | -1 | +0.5 | 0 |
| For Extreme Voices | Very deep | cut | -12 | -6 | -4 | -3.5 | -3 | -2 | -0.5 | +0.5 | +1.5 | +2.5 | +3 | +2 | +1 | 0 |
| For Extreme Voices | Very high | cut | cut | cut | -8 | +1 | +3 | +2 | 0 | -0.5 | -1.5 | -2.5 | -3 | -3 | -1.5 | -0.5 |
| Walkie Talkie | - | cut | cut | cut | cut | cut | -6 | 0 | +1 | +3 | +4 | +3 | cut | cut | cut | cut |
| General Boost | - | cut | -12 | -3 | +2 | +3 | +2 | +2 | +2 | +3 | +3.5 | +4 | +4 | +3 | +2 | +1 |
| Dynamic Voice | - | cut | -12 | -2 | +2.5 | +3 | 0 | -3 | -2 | 0 | +1.5 | +3 | +4 | +2.5 | +1 | -1 |
| Balanced | - | cut | -12 | -5 | -1 | 0 | -1 | -1.5 | -0.5 | 0 | +0.5 | +1 | +1 | +0.5 | +0.5 | 0 |
| Less Nasal | - | cut | -12 | -5 | 0 | +1 | +0.5 | 0 | -2 | -4 | -3.5 | -1 | +0.5 | +0.5 | 0 | 0 |

## Rules
| Id | Requirement |
|---|---|
| EP-R1 | A preset loads its 15 bands and leaves Output gain alone |
| EP-R2 | Switching the pitch keeps the preset and changes only the curve |
| EP-R3 | Any change of the curve by hand selects Custom; Cancel brings the preset back |
| EP-R4 | Own and hidden presets survive a restart and are part of settings export and import. Reset Defaults keeps them; a file with unreadable presets is copied to `settings.damaged-presets.json` first |
| EP-R5 | Names: 1 to 40 characters, unique; at most 50 own presets |
| EP-R6 | Hiding the active preset keeps the sound; Flat cannot be hidden |
| EP-R7 | The measured response is within 1 dB of every point that is not removed |

## Implementation
- **Catalogue:** `EqPresetCatalog` (backend) becomes the only source of the curves. New `EqVoicePreset` (id, title, curves by pitch) and
  enum `VoicePitch` (`low`, `general`, `high`). The copies in `nodePresets.ts` go away.
- **Own and hidden presets:** `EqPresetLibraryModel` in the settings file (schema 8), changed through `EqPresetLibraryService`:
  `m_save(title, curve)`, `m_update(preset_id, changes)` (`title`, `hidden` or both), `m_delete(preset_id)`, each returning `ServiceResult`.
  `EqPresetSectionReader` reads the saved section, for loading and for import. An import takes over an
  equalizer curve with its preset name as a whole or not at all (`EqCurveImportRules`).
- **All-filter presets:** each names a voice preset (`eqPreset`) instead of its own 10-band curve, loaded in the
  pitch in use: close balanced and close noisy → Balanced; construction and far noisy → Voice Clarity; far quiet
  and broadcast → Radio Host. When the presets cannot be loaded the curve stays and a message says so.
- **Damaged curve:** a saved curve whose lists do not fit together starts flat with a warning, and the file is copied to
  `settings.damaged-equalizer.json`.
- **API:** `EqPresetController`: `GET` and `POST /api/eq/presets`, `PUT` and `DELETE /api/eq/presets/<id>`.
- **Active preset:** stored in the existing `active_preset` as `radio:low`, `radio:general` or `own:<id>`; empty means Custom.
- **Webapp:** `RaEqPresetBar.vue` replaces the common preset bar in the equalizer popup; `eqPresets.ts` holds its logic.
  Limits and curve types are in `constants/eqLimits.ts` and `constants/eqCurveTypes.ts`.
- **Upgrade to schema 8:** curves stay as they are. A saved old preset name becomes Custom.

## For Extreme Voices
This preset protects a voice that is already extreme; it does not make a voice extreme. The name starts with "For" and
a line under the list says so: "For very high or very deep voices. Keeps them natural; does not change your pitch."
"Very high" softens shrill 2.5-6 kHz and adds body; "Very deep" takes out rumble and mud and adds clarity.

## Tests
Catalogue and response (EP-R7) on all curves; the library rules, restart and upgrade; the API including bad names; the
webapp logic (Custom, pitch, hide); each preset on the recorded voices. By hand: listening with a low and a high voice.

## Decided here (veto any)
1. The seven old presets are replaced. Bright, Warm and both microphone-distance presets disappear.
2. "Dynamic Voice" means the punchy sound of a dynamic broadcast microphone. An equalizer cannot even out or liven up
   loudness; the compressor does that.
3. Walkie Talkie is only the narrow sound. Distortion and hiss would need a new effect.
4. Choosing a preset switches to 15 bands, because fewer cannot draw these curves.
