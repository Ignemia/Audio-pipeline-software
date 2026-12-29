# M06 Plan v1.2: Monitor Output Device Selection (Task 6-004, fixes `KD-006`), Implemented and verified

> **Status (v1.2, 2026-12-09): approved 2026-12-08 (D1-D5, entry 20261208-015) and IMPLEMENTED (commit e96452e; the server-side hardware monitor path of Task 21-002A builds on it).** v1.1 added §8, the per-file implementation detail; §2 gives the signatures as planned (see "As built today"). Webapp-only change; no server, DSP, settings-schema or golden-vector change.
> **Closed:** the implementation code review is done (5 findings fixed), and manual Test Case 19 (MT-6004-01..06) with the live `KD-006` check was verified by the user on 2026-12-12; Task 6-004 is closed and `KD-006` is `Resolved`. No unit tests were written then: there was no JS test runner (user decision 2026-12-10, M04 plan O3).
> **Interactive view**: docs deck `docs/plans/index.html#/milestone?m=m06&tab=plan` (data: `docs/deck_data/plans/m06.json`).
> **Defect**: [`KNOWN_DEFECTS.md` `KD-006`](../../KNOWN_DEFECTS.md).
> **References** (platform APIs, not DSP, so the `docs/dsp_research/` gate does not apply):
> - W3C *Web Audio API 1.1*, `AudioContext.setSinkId()` / `sinkId` / `onsinkchange`: https://www.w3.org/TR/webaudio-1.1/#dom-audiocontext-setsinkid
> - W3C *Audio Output Devices API* (`audiooutput` kind, permission model): https://www.w3.org/TR/audio-output/
> - W3C *Media Capture and Streams*, `enumerateDevices()` label/ID exposure before permission: https://www.w3.org/TR/mediacapture-streams/#dom-mediadevices-enumeratedevices
> - MDN `AudioContext.setSinkId()` (Chromium 110+, not in Firefox/Safari): https://developer.mozilla.org/docs/Web/API/AudioContext/setSinkId

---

## As built today

> §0 to §8 below are the plan of 2026-12-08, kept as written. Where they differ, this part applies.

- `#ra-cfg-phones` is in `RaSettingsDevices.vue` on the Settings page; `GlobalSettingsModal.vue` and `wsGlobalPopup.ts` are gone. The choice waits for **OK** and is applied from `settingsEdit.ts`. The list has two groups: through this browser page, and (Task 21-002A) directly from the server.
- The dropdown is always enabled. Without `AudioContext.setSinkId` the browser group holds only the default output, and a hint says that choosing a device needs Chrome or Edge.
- Devices with the same name are told apart as "name (2)", "name (3)" (`disambiguateLabels` in `MonitorOutputDeviceCatalog.ts`).
- The player is `BrowserAudioMonitorPlayer.ts`; the sink choice is in `audio/MonitorSinkRouter.ts`. The default output is no longer saved as a label: an empty name means the default output (`workstation/wsMonitorOutput.ts`, `applyMonitorOutput`). With a server-side monitor `applyMonitorOutput` does nothing, and a missing device is reported once per browser tab.
- The webapp now has a JS test runner (`node --test tests/*.test.ts`). `settingsDraft.test.ts` covers the monitor choice of the Settings page; the sink routing itself has no test.

## 0. Problem

`#ra-cfg-phones` in `GlobalSettingsModal.vue` lists three hardcoded mockup strings. The selection is saved (`globalState.phones` → server `monitor_device_name`) but never applied: `BrowserAudioMonitorPlayer` always connects to `audioCtx.destination`, the OS default device. Milestone 06 Task 6-003 only ever specified "active OS output device", so no task covered device routing.

## 1. Behaviour After the Fix

1. Opening **Application Settings** lists the machine's real output devices. The first option is always `Browser Page Output (OS Default)`.
2. Chromium hides device names and IDs until the page has a media permission. The server captures the mic, so the page normally has none. In that case a **Show device names** button appears under the dropdown; clicking it calls `getUserMedia({ audio: true })` once, stops the tracks at once (no audio is captured), and re-lists the devices. The prompt is never shown without that click.
3. Pressing **OK** routes the monitor to the chosen device at once if Monitor is on, and on every later Monitor start (the `AudioContext` is recreated on each start, so the sink is re-applied after creation).
4. If the saved device is missing (unplugged, renamed) the monitor plays on the OS default and a toast says so once. Plugging it back in (`devicechange`) routes it back.
5. In browsers without `AudioContext.setSinkId` (Firefox, Safari) the dropdown is disabled and a note says routing needs Chrome or Edge; playback stays on the OS default.

## 2. Classes, Modules & Signatures

| Item | Kind | Change | File |
|---|---|---|---|
| `MonitorOutputDevice` | interface | new | `frontend/webapp/src/types/monitorOutput.ts` |
| `MonitorOutputDeviceCatalog` | class | new | `frontend/webapp/src/audio/MonitorOutputDeviceCatalog.ts` |
| `BrowserAudioMonitorPlayer` | class | edit | `frontend/webapp/src/audio/MonitorRingWorklet.ts` |
| `wsMonitorOutput` | module | new | `frontend/webapp/src/workstation/wsMonitorOutput.ts` |
| `wsGlobalPopup` | module | edit | `frontend/webapp/src/workstation/wsGlobalPopup.ts` |
| `wsBridge` | module | edit | `frontend/webapp/src/workstation/wsBridge.ts` |
| `GlobalSettingsModal.vue` | SFC | edit | `frontend/webapp/src/components/GlobalSettingsModal.vue` |
| `pipelineDefaults.ts` | constants | edit | `frontend/webapp/src/constants/pipelineDefaults.ts` |
| `.ra-form-hint` | style | new | `frontend/webapp/src/styles/ws-3-eq-forms.styl` (697 → ~706 of 750 lines) |

```ts
// types/monitorOutput.ts
export interface MonitorOutputDevice { deviceId: string; label: string; groupId: string; }
export interface MonitorOutputListing { devices: MonitorOutputDevice[]; labelsHidden: boolean; }

// audio/MonitorOutputDeviceCatalog.ts  (stateless wrapper over navigator.mediaDevices)
export class MonitorOutputDeviceCatalog {
  static DEFAULT_LABEL = 'Browser Page Output (OS Default)'; // == server SettingsSchemaConstants.DEFAULT_MONITOR_DEVICE_NAME
  static DEFAULT_SINK_ID = '';                                 // '' = the context's default device (spec)
  static PSEUDO_IDS: readonly string[] = ['default', 'communications']; // Chromium aliases, covered by DEFAULT_LABEL
  isRoutingSupported(): boolean;                               // 'setSinkId' in AudioContext.prototype && mediaDevices present
  listOutputs(): Promise<MonitorOutputListing>;                // enumerateDevices() -> 'audiooutput', minus pseudo/unnamed
  requestLabels(): Promise<boolean>;                           // getUserMedia({audio:true}) then stop every track
  isDefaultLabel(label: string): boolean;
  resolveSinkId(label: string, devices: MonitorOutputDevice[]): string; // exact label match, else DEFAULT_SINK_ID
  onDeviceChange(handler: () => void): () => void;             // add 'devicechange' listener, returns remover
}

// audio/MonitorRingWorklet.ts (additions)
interface SinkCapableAudioContext extends AudioContext { setSinkId(id: string): Promise<void>; readonly sinkId: unknown; }
private sinkId = '';
private onSinkFallback: ((requestedId: string) => void) | null = null;
public async setOutputDevice(sinkId: string): Promise<boolean>; // store; apply now if a context is open
public getOutputDevice(): string;
public setSinkFallbackHandler(handler: ((requestedId: string) => void) | null): boolean;
private async applySinkId(): Promise<boolean>;                   // called by prepareAudioContext() after creation;
                                                                 // on reject: fall back to '' and call onSinkFallback

// workstation/wsMonitorOutput.ts
export const monitorOutput = reactive({ devices: [] as MonitorOutputDevice[], labelsHidden: false,
                                        routingSupported: boolean, missingLabel: '' });
export async function refreshMonitorOutputs(): Promise<boolean>;
export async function grantMonitorOutputLabels(): Promise<boolean>;
export async function applyMonitorOutput(label: string): Promise<boolean>; // resolve -> player.setOutputDevice; toast once if missing
export function initMonitorOutputWatcher(): () => void;                  // devicechange -> re-apply globalState.phones
```

TypeScript 5.7's `lib.dom.d.ts` only types `HTMLMediaElement.setSinkId`, hence the local `SinkCapableAudioContext` interface (feature-checked at runtime, no `any`).

## 3. Sequences

**Apply on OK**: `GlobalSettingsModal` → `applyGlobalPopup()` → `globalState.phones = globalTemp.phones` → `syncGlobalSettings({ phones })` (unchanged) → `applyMonitorOutput(phones)` → `MonitorOutputDeviceCatalog.resolveSinkId()` → `player.setOutputDevice(id)` → `audioCtx.setSinkId(id)` if a context is open.

**Monitor start**: `toggleMonitor()` → `player.prepareAudioContext()` → `new AudioContext()` → `applySinkId()` → worklet → `start()` (unchanged).

**Startup / hydrate**: `applyHydratedSettings()` sets `globalState.phones` (unchanged) → `applyMonitorOutput(globalState.phones)`; `initBridge()` calls `initMonitorOutputWatcher()`, `disposeBridge()` removes it.

## 4. Persistence

The saved value stays the **device label** in `phones` / `monitor_device_name`. Browser `deviceId`s are per origin and reset when site data is cleared, so they are resolved from the label at apply time. No server or schema change: the server default is already `Browser Page Output (OS Default)`. Only the webapp default in `pipelineDefaults.ts` (`'Headphones (Sony INZONE H9)'`) changes to `MonitorOutputDeviceCatalog.DEFAULT_LABEL`. Saved legacy mockup values that match no device fall back to the default with the one-time notice.

## 5. Steps

| Step | Work | Gate |
|---|---|---|
| S1 | `MonitorOutputDevice` type + `MonitorOutputDeviceCatalog` | `typecheck` |
| S2 | `BrowserAudioMonitorPlayer.setOutputDevice` / `applySinkId` | `typecheck` |
| S3 | `wsMonitorOutput.ts`; hook into `wsGlobalPopup`, `wsBridge` | `typecheck` |
| S4 | `GlobalSettingsModal.vue` real options, label button, unsupported note; `pipelineDefaults.ts` default | `check:standards`, `typecheck`, `build` |
| S5 | Docs: `KD-006` resolved, `POC_DEVELOPMENT_PLAN.md` Task 6-004, `GUI_SPECIFICATION.md` `#ra-cfg-phones`, `MANUAL_TESTING_PLAN.md` case, deck data; restart `main.py` | full gate |

## 6. Tests

The webapp has no JS unit-test runner and adding one is out of scope, so verification is the frontend gate plus manual cases (added to `MANUAL_TESTING_PLAN.md`):

| ID | Check |
|---|---|
| MT-6004-01 | Dropdown lists the real devices (INZONE H9, Scarlett 2i2, speakers) after **Show device names**. |
| MT-6004-02 | Monitor ON, select INZONE, OK: audio moves to the headset without toggling Monitor. |
| MT-6004-03 | Monitor OFF→ON and page reload keep the chosen device. |
| MT-6004-04 | Unplug the chosen device: audio falls to OS default with one toast; replug: audio returns. |
| MT-6004-05 | Firefox: dropdown disabled with the Chrome/Edge note; monitor plays on OS default. |
| MT-6004-06 | Rec A/B stop with Monitor previously on resumes on the chosen device. |

Python suite, golden vectors and architecture tests are unaffected (no `src/` change) but run as part of the full gate.

## 7. Decisions for Review

- **D1** Persist the label, not the `deviceId` (§4). Duplicate labels (two identical headsets) resolve to the first match.
- **D2** The microphone permission prompt appears only after an explicit **Show device names** click, with the reason stated next to the button.
- **D3** Out of scope: the **AEC echo-test burst** (`AecEchoTestBurstPlayer`) stays on the OS default, and the **AEC loopback reference** (`refDevice`, server-side WASAPI) is not linked to the monitor device. With the monitor on headphones there is no speaker echo for the AEC to cancel; linking the two is a separate change if wanted.
- **D4** No fallback via an `<audio>` element + `MediaStreamDestination` for Firefox: it adds latency and a second code path to the monitor; the dropdown is disabled there instead.
- **D5** On approval, Task 6-004 is added to Milestone 06 in `POC_DEVELOPMENT_PLAN.md` / `milestones.json`, which reopens M06 until it is done.

---

## 8. Implementation Detail (per file, in step order)

Code below is the intended implementation; names, guards and messages are part of the review. Line counts after the change stay under the 500-line limit (largest: `MonitorRingWorklet.ts` 326 → ~365).

### S1a `frontend/webapp/src/types/monitorOutput.ts` (new, ~12 lines)

```ts
// Browser audio output devices for the live monitor (KD-006).
export interface MonitorOutputDevice {
  deviceId: string;
  label: string;
  groupId: string;
}

export interface MonitorOutputListing {
  devices: MonitorOutputDevice[];
  labelsHidden: boolean; // Chromium hides names/IDs until the page has a media permission
}
```

### S1b `frontend/webapp/src/audio/MonitorOutputDeviceCatalog.ts` (new, ~85 lines)

```ts
// Stateless wrapper over navigator.mediaDevices for choosing the live monitor output (KD-006).
import type { MonitorOutputDevice, MonitorOutputListing } from '../types/monitorOutput';

export class MonitorOutputDeviceCatalog {
  static DEFAULT_LABEL = 'Browser Page Output (OS Default)';
  static DEFAULT_SINK_ID = '';
  static PSEUDO_IDS: readonly string[] = ['default', 'communications'];

  public isRoutingSupported(): boolean {
    return typeof AudioContext !== 'undefined' && 'setSinkId' in AudioContext.prototype && Boolean(navigator.mediaDevices);
  }

  public async listOutputs(): Promise<MonitorOutputListing> {
    const empty: MonitorOutputListing = { devices: [], labelsHidden: false };
    if (!navigator.mediaDevices || typeof navigator.mediaDevices.enumerateDevices !== 'function') return empty;
    try {
      const outputs = (await navigator.mediaDevices.enumerateDevices()).filter((d) => d.kind === 'audiooutput');
      const devices = outputs
        .filter((d) => d.deviceId !== '' && d.label !== '' && !MonitorOutputDeviceCatalog.PSEUDO_IDS.includes(d.deviceId))
        .map((d) => ({ deviceId: d.deviceId, label: d.label, groupId: d.groupId }));
      return { devices, labelsHidden: outputs.length > 0 && outputs.every((d) => d.label === '') };
    } catch {
      return empty;
    }
  }

  public async requestLabels(): Promise<boolean> {
    if (!navigator.mediaDevices || typeof navigator.mediaDevices.getUserMedia !== 'function') return false;
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      for (const track of stream.getTracks()) track.stop();
      return true;
    } catch {
      // NotReadableError (mic held exclusively by the server) still leaves the permission granted;
      // the caller re-lists and checks labelsHidden rather than trusting this result.
      return false;
    }
  }

  public isDefaultLabel(label: string): boolean {
    return !label || label === MonitorOutputDeviceCatalog.DEFAULT_LABEL;
  }

  public resolveSinkId(label: string, devices: MonitorOutputDevice[]): string {
    if (this.isDefaultLabel(label)) return MonitorOutputDeviceCatalog.DEFAULT_SINK_ID;
    const hit = devices.find((d) => d.label === label);
    return hit ? hit.deviceId : MonitorOutputDeviceCatalog.DEFAULT_SINK_ID;
  }

  public onDeviceChange(handler: () => void): () => void {
    const md = navigator.mediaDevices;
    if (!md) return () => undefined;
    md.addEventListener('devicechange', handler);
    return () => md.removeEventListener('devicechange', handler);
  }
}
```

### S2 `frontend/webapp/src/audio/MonitorRingWorklet.ts` (edit, ~+40 lines)

```ts
// top of file, after StreamEndedHandler
type SinkFallbackHandler = (requestedId: string) => void;
interface SinkCapableAudioContext extends AudioContext {
  setSinkId(sinkId: string): Promise<void>;
  readonly sinkId: unknown; // string, or AudioSinkInfo for { type: 'none' }
}

// fields
private sinkId = '';
private onSinkFallback: SinkFallbackHandler | null = null;

// public API
public getOutputDevice(): string {
  return this.sinkId;
}

public setSinkFallbackHandler(handler: SinkFallbackHandler | null): boolean {
  this.onSinkFallback = handler;
  return true;
}

public async setOutputDevice(sinkId: string): Promise<boolean> {
  this.sinkId = sinkId;
  return this.applySinkId(); // no open context: stored, applied by the next prepareAudioContext()
}

private async applySinkId(): Promise<boolean> {
  const ctx = this.audioCtx as SinkCapableAudioContext | null;
  if (!ctx || ctx.state === 'closed' || typeof ctx.setSinkId !== 'function') return true;
  if (ctx.sinkId === this.sinkId) return true;
  const requested = this.sinkId;
  try {
    await ctx.setSinkId(requested);
    return true;
  } catch {
    this.sinkId = '';
    try {
      await ctx.setSinkId('');
    } catch {
      /* already on the default device */
    }
    if (this.onSinkFallback) this.onSinkFallback(requested);
    return false;
  }
}
```

`prepareAudioContext()`: inside the `if (!this.audioCtx || closed)` block, after `this.gainNode.connect(this.audioCtx.destination)`, add `await this.applySinkId();`. That covers Monitor start, the AEC-burst pause/resume path and resume after Rec A/B, since all of them go through `start()` → `prepareAudioContext()`. The buffer-source fallback (used when `AudioWorklet` is unavailable) plays through the same context, so it follows the sink too.

### S3a `frontend/webapp/src/workstation/wsMonitorOutput.ts` (new, ~70 lines)

```ts
// Monitor output device selection (KD-006): lists browser audiooutput devices and routes the live monitor.
import { reactive } from 'vue';
import { MonitorOutputDeviceCatalog } from '../audio/MonitorOutputDeviceCatalog';
import type { MonitorOutputDevice } from '../types/monitorOutput';
import { showToast } from './wsBridge';
import { globalState } from './wsState';
import { player } from './wsTransport';

const catalog = new MonitorOutputDeviceCatalog();
const TOAST_MS = 5200;

export const monitorOutput = reactive({
  devices: [] as MonitorOutputDevice[],
  labelsHidden: false,
  routingSupported: catalog.isRoutingSupported(),
  missingLabel: '', // label already reported as missing; suppresses repeat toasts
});

export async function refreshMonitorOutputs(): Promise<boolean> {
  const listing = await catalog.listOutputs();
  monitorOutput.devices = listing.devices;
  monitorOutput.labelsHidden = listing.labelsHidden;
  return true;
}

export async function grantMonitorOutputLabels(): Promise<boolean> {
  await catalog.requestLabels();
  await refreshMonitorOutputs();
  if (monitorOutput.labelsHidden) {
    showToast('Device names are still hidden. Allow microphone access for this page in the browser (site settings).', 'error', TOAST_MS);
    return false;
  }
  await applyMonitorOutput(globalState.phones); // a saved device may resolve now
  return true;
}

export async function applyMonitorOutput(label: string): Promise<boolean> {
  if (!monitorOutput.routingSupported) return false;
  await refreshMonitorOutputs();
  const sinkId = catalog.resolveSinkId(label, monitorOutput.devices);
  const found = catalog.isDefaultLabel(label) || sinkId !== MonitorOutputDeviceCatalog.DEFAULT_SINK_ID;
  if (!found && monitorOutput.missingLabel !== label) {
    const msg = monitorOutput.labelsHidden
      ? `Monitor plays on the OS default. Open Settings → Show device names to route it to "${label}".`
      : `Monitor device "${label}" not found; playing on the OS default.`;
    showToast(msg, 'error', TOAST_MS);
  }
  monitorOutput.missingLabel = found ? '' : label;
  return player.setOutputDevice(sinkId);
}

export function initMonitorOutputWatcher(): () => void {
  player.setSinkFallbackHandler(() => {
    showToast('Could not open the selected monitor device; playing on the OS default.', 'error', TOAST_MS);
  });
  return catalog.onDeviceChange(() => void applyMonitorOutput(globalState.phones));
}
```

The `wsBridge` ↔ `wsMonitorOutput` import cycle is the same shape as the existing `wsBridge` ↔ `wsTransport` cycle: every cross-module use happens inside function bodies at runtime, never at module evaluation.

### S3b `frontend/webapp/src/workstation/wsGlobalPopup.ts` (edit)

- import `{ applyMonitorOutput, refreshMonitorOutputs } from './wsMonitorOutput'`.
- `openGlobalPopup()`: add `void refreshMonitorOutputs();` before `ui.globalOpen = true;`.
- `applyGlobalPopup()`: after `globalState.phones = globalTemp.phones;` add `void applyMonitorOutput(globalState.phones);`. The existing `syncGlobalSettings({ phones })` / full-snapshot sync is unchanged.

### S3c `frontend/webapp/src/workstation/wsBridge.ts` (edit)

- import `{ applyMonitorOutput, initMonitorOutputWatcher } from './wsMonitorOutput'`; module field `let stopDeviceWatch: (() => void) | null = null;`.
- `applyHydratedSettings()`: after the `monitor_device_name` line add `void applyMonitorOutput(globalState.phones);`. This one hook covers initial load, Import Settings (`wsSettingsTransfer.ts:181`) and Reset Defaults (`wsSync.ts:155`).
- `initBridge()`: after `bridge.online = true;` add `if (!stopDeviceWatch) stopDeviceWatch = initMonitorOutputWatcher();`.
- `disposeBridge()`: add `if (stopDeviceWatch) stopDeviceWatch(); stopDeviceWatch = null;`.

### S4a `frontend/webapp/src/components/GlobalSettingsModal.vue` (edit, ~+25 lines)

```ts
// <script setup> additions
import { MonitorOutputDeviceCatalog } from '../audio/MonitorOutputDeviceCatalog';
import { grantMonitorOutputLabels, monitorOutput } from '../workstation/wsMonitorOutput';

const phonesOptions = computed(() => {
  const opts = [{ value: MonitorOutputDeviceCatalog.DEFAULT_LABEL, label: 'Browser Page Output (Active OS Output Device)' }];
  for (const d of monitorOutput.devices) opts.push({ value: d.label, label: d.label });
  const saved = globalTemp.phones;
  if (saved && !opts.some((o) => o.value === saved)) {
    opts.push({ value: saved, label: `${saved} (${monitorOutput.labelsHidden ? 'names hidden' : 'not connected'})` });
  }
  return opts;
});
```

```vue
<!-- replaces the three hardcoded <option>s under #ra-cfg-phones -->
<select id="ra-cfg-phones" v-model="globalTemp.phones" class="ra-form-select" :disabled="!monitorOutput.routingSupported">
  <option v-for="o in phonesOptions" :key="o.value" :value="o.value">{{ o.label }}</option>
</select>
<div v-if="!monitorOutput.routingSupported" class="ra-form-hint">
  Choosing a monitor device needs Chrome or Edge. This browser plays the monitor on the OS default output.
</div>
<div v-else-if="monitorOutput.labelsHidden" class="ra-form-hint">
  The browser hides device names until this page has microphone permission. The server still captures your mic; the page only asks so it can list outputs.
  <button type="button" class="ra-btn-secondary" @click="grantMonitorOutputLabels()">Show device names</button>
</div>
```

The saved-but-absent option keeps the `<select>` from rendering blank and lets OK keep the user's choice for when the device returns.

### S4b `frontend/webapp/src/styles/ws-3-eq-forms.styl` (edit, after `.ra-form-select:focus`)

```styl
.ra-form-hint {
  margin-top: 6px;
  font-size: 11px;
  line-height: 1.45;
  color: var(--text-muted);
}
.ra-form-hint .ra-btn-secondary {
  margin-top: 6px;
  padding: 3px 10px;
  font-size: 11px;
}
```

### S4c `frontend/webapp/src/constants/pipelineDefaults.ts` (edit)

`phones: 'Headphones (Sony INZONE H9)'` → `phones: MonitorOutputDeviceCatalog.DEFAULT_LABEL` (import added). Matches the server default `SettingsSchemaConstants.DEFAULT_MONITOR_DEVICE_NAME`; your saved settings keep whatever you chose.

### S4d `toggleMonitor()` toast (`wsTransport.ts`, one string)

`'🎧 Live browser monitoring active (48 kHz mono → active browser output)'` → names the device: ``→ ${globalState.phones}`` when a non-default device is routed, else the current text. (`wsTransport` already imports from `wsState`; add `globalState`.)

### S5 Docs and gates

- `KNOWN_DEFECTS.md` `KD-006` → `Resolved (Task 6-004)` with the resolution summary; `POC_DEVELOPMENT_PLAN.md` Milestone 06 gets Task 6-004 with its checkboxes (D5); `GUI_SPECIFICATION.md` describes `#ra-cfg-phones`; `MANUAL_TESTING_PLAN.md` gets MT-6004-01..06; `docs/deck_data/plans/m06.json` status → `done`; regenerate deck data (`py tools/docs_extractor/__init__.py`, `--verify`).
- Gates: `check:standards`, `typecheck`, `build` (webapp); `ruff`, `pyrefly`, `pytest tests/architecture/ -q`, `pytest -q` (unchanged Python, run as the full gate).
- Rebuild `frontend/webapp/dist`, restart `main.py` with the same flags, then run MT-6004-01..06 with the INZONE H9 and Scarlett 2i2.

### Risks

| Risk | Handling |
|---|---|
| Server opens the mic in WASAPI exclusive mode, so `getUserMedia` fails with `NotReadableError` | Permission is still granted; names appear after the re-list (S1b comment). If not, the toast points to site settings. |
| `setSinkId` rejects (device vanished between list and apply) | `applySinkId` falls back to `''` and toasts once (S2, S3a). |
| `devicechange` fires repeatedly while a USB device enumerates | Each event re-resolves the same label; `missingLabel` stops repeat toasts; `setSinkId` is skipped when the sink already matches. |
| Page served over plain HTTP from another machine (not `localhost`) | `navigator.mediaDevices` is undefined outside secure contexts → `routingSupported` false, dropdown disabled with the note. |
