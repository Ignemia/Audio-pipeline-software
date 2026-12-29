# M-GUI: New GUI and rename to Simply Voice, implementation plan

Status: **implemented, revision 3**, merged to `dev` with PR #7 (ff49f735). Milestone M-GUI in Phase 4. Go given on 2026-12-26 with the condition that all old settings migrate. Branch `feature/M-GUI-simply_voice`, based on `origin/dev` fc99e23b (EQ included).
Design: "Simply Voice app" artifact, version `1798294447-4405`. Re-check the version before each screen, because the design may still change.

## 1. Rules

- The design decides how things look. Where the "Shared elements" page differs from a screen, the screen wins.
- Behaviour, element ids and live data stay as they are. Numbers in the design are placeholders.
- Every sub-tab of every node is compared with the design, in Basic and in Advanced.
- The settings file changes only for card positions (section 5) and its folder (section 6). No change to the sound and no golden vector change; nodes only report their delay (section 4).
- No new JS library.

## 2. What changes

| Area | Today | New |
|---|---|---|
| Frame | Title bar plus a top bar with nine pills | Title bar, four tabs (Graph view, Stats, Settings, Compare), status bar with Filter time and Total delay |
| Graph view | 190 px cards, cogwheel button | 240 x 150 px cards with coloured headers, round Add, Monitor and Record buttons |
| Stats | Does not exist | Six tiles fed by the existing telemetry |
| Settings | Dialog | Full page, OK and Cancel at the top right |
| Compare | Separate page `review.html` | Tab in the app; the old address keeps working |
| Node dialogs | One long page, mode switch in the header | Basic/Advanced tab row, then sub-tabs |
| Right click | Nothing | Provisional context menu (section 4) |
| Testing controls | Always visible | Only in the test environment (section 4) |
| Name | ResonantAudio | Simply Voice (section 6) |

### Sub-tabs per node

| Node | Basic | Advanced |
|---|---|---|
| Mic Input | Input, Signal | Input, Signal |
| Noise Gate | none | Levels, Timing, Detection |
| Echo Cancellation | Echo, Reverb | Echo, Suppression, Reverb |
| High-Pass | none | none |
| Speech Gate | Detection, Timing | Detection, Timing, Output |
| AI Denoise | Processing, Models (Performance while the GPU priority box is shown) | Processing, Models, Performance |
| Compressor | none | Levels, Timing, Detection |
| Limiter | none | Levels, Timing |
| Virtual Output | none | Routing, Levels |
| ANC Input | Source, Alignment | Device, Signal |
| ANC Filter | Cancellation, Alignment | Algorithm, Tuning |
| Graphic EQ | none | none |

## 3. Styles

Since `e4493b35a` the style files are named by content (`tokens.styl`, `node-card.styl`, `virtual-input.styl`, ...). The `sv-*` and `ws-*` names below are the ones this plan was built with; the colours the game warning window copies are in `tokens.styl`.

- The design's `tokens.css` becomes `sv-0-tokens.styl`, which the app loads first (`review.html` only forwards to the Compare tab and loads no styles). The old variable names stay as aliases, so existing rules pick up the new colours.
- Fixed hex colours in `ws-1` to `ws-9` and the `.vue`/`.ts` files become tokens; `review-page.styl` is removed. Canvas code reads them through the existing `eqTheme.ts` approach.
- New files, each under the 750-line limit: `sv-1-shell.styl`, `sv-2-controls.styl`, `sv-3-dialogs.styl`, `sv-4-nodes.styl`, `sv-5-stats.styl`, `sv-6-settings.styl`, `sv-7-small-dialogs.styl`, `sv-8-node-dialogs.styl`, `sv-9-node-dialogs-compact.styl`, `sv-10-compare.styl`, `sv-11-compare-take.styl`, `sv-12-compare-compact.styl`, and the helper `token-mix.styl`. `workstation.styl` loads them.
- Design classes `sv-*` become `ra-*` (`.sv-subtabs` becomes `.ra-subtabs`). Nothing is styled by id. Capture leftovers in the design CSS (`.sv-board`, `!important`, fixed select widths) are not copied.
- Dropdowns stay real `<select>` elements. The browser's customizable select (`appearance: base-select`) gives them the design's look, so no own dropdown component is needed; browsers without it show their own list.
- `frontend/shared` tokens stay unchanged, so the docs deck keeps its look.
- Roboto Mono is the only font (user decision, 2026-12-28, instead of the design's Inter). It ships as local `woff2` files with its OFL licence. The app must work offline and must not call Google Fonts.
- The game warning window copies its colours from `sv-0-tokens.styl`, and a test compares the main ones. `GameWarningThemeConstants` changes in the same commit.

## 4. New code

All paths are under `frontend/webapp/src`.

| File | Contents |
|---|---|
| `constants/appInfo.ts` | `APP_NAME` |
| `constants/appTabs.ts` | `type AppTab = 'graph' \| 'stats' \| 'compare' \| 'settings'`; `APP_TABS: readonly AppTabInfo[]`; `hashOf(tab)`, `parseAppHash(hash: string): AppTab`, `compareHash(takeId)`, `takeIdOf(hash)` |
| `constants/nodeSubTabs.ts` | `NODE_SUB_TABS: Partial<Record<NodeId, Partial<Record<ConfigMode, readonly SubTab[]>>>>`, the table in section 2; `LIVE_TAB`, `MAIN_TAB`, `SPLIT_TABS` (the speech detector's Model tab) and `splitTabOf` (when it is split off) |
| `constants/addNodeMenu.ts`, `settingsLayout.ts`, `windowLayout.ts` | `addNodeSections(blockedReason)`; the Settings sections and the size that shows them all; the size below which the window is compact |
| `workstation/useAppTab.ts` | `activeTab: Ref<AppTab>`; `openAppTab(tab)`; `followAddress()`, built on the address hash |
| `workstation/viewRules.ts`, `windowLayout.ts` | what belongs to the graph view only and what Escape discards; `isCompact`, `isTightDialog` (a node dialog is tight below 740 px of height), `canvasScale` |
| `workstation/subTabs.ts`, `tabStep.ts`, `liveCardRoom.ts`, `liveCardDecision.ts` | the open sub-tab of each node and which tabs a dialog has; arrow keys in a tab row; whether a dialog has room for its live card (measured in the page, decided without it) |
| `workstation/placement.ts`, `selectFace.ts`, `minusSign.ts`, `liveTelemetry.ts` | menus and help boxes stay inside the window; what a closed dropdown shows and the side and width of its open list; the minus sign; live readouts of the dialogs |
| `workstation/statsView.ts` | `buildStatsTiles({ telemetry, stream, isRunning, isAnswering }: StatsInput): StatsTile[]`, a pure function |
| `components/RaAppTabs.vue`, `RaAppStatusBar.vue` | Main tabs and status bar |
| `components/RaGraphActions.vue` | Round Monitor and Record buttons, same ids and handlers as today |
| `components/RaStatsPage.vue`, `RaStatTile.vue` | Stats |
| `components/RaSettingsPage.vue`, `RaSettingsPresets.vue`, `RaSettingsDevices.vue`, `RaSettingsBuffer.vue`, `RaSettingsStorageCard.vue` | Replace `GlobalSettingsModal.vue`; a small window shows one section at a time |
| `workstation/settingsSession.ts` | Keeps unsaved settings until OK or Cancel |
| `workstation/settingsDraft.ts`, `settingsNotice.ts`, `savedChange.ts`, `speakerShare.ts`, `telemetryAge.ts`, `telemetryFreshness.ts` | what an unsaved setting keeps; the one-time settings message; a graph change only once the server took it; the monitor waits for another sound; old telemetry shows as a dash |
| `review/reviewFormat.ts`, `review/reviewSnapshot.ts`, `constants/reviewSnapshot.ts` | how Compare words a take and its recorded settings |
| `components/RaComparePage.vue`, `RaReviewSidebar.vue`, `RaReviewWorkspace.vue`, `RaReviewTrackCard.vue`, `RaReviewDetails.vue` | Compare; `review.html` only forwards to it |
| `constants/contextMenu.ts` | `type MenuTarget = { kind: 'node'; id: NodeId } \| { kind: 'canvas' }`; `type MenuAction`; `menuItemsFor(facts: NodeMenuFacts \| null): MenuItem[]` |
| `workstation/contextMenu.ts` | `openContextMenu(target, x, y)`; `closeContextMenu()`; `runMenuAction(action: MenuAction): void` |
| `components/RaContextMenu.vue` | Draws the items; knows nothing about nodes, so the final design can replace it alone |
| `components/RaTestEnvironmentBar.vue` | Replaces `TopRibbon.vue` |
| `components/panels/RaSubTabs.vue` | Props `type`, `adv`, `isSplit`, `extraTab`; one slot per tab |
| `components/RaTabRow.vue` | Every tab row: props `tabs`, `active`, `tabClass`, `activeClass`; emits `select`; arrow keys, `role="tablist"` |
| `components/RaDialogCloseButton.vue` | The close button of the dialogs |

Changed: `RaAppWorkstation`, `RaNodeModal`, `RaNodeCard`, `RaPipelineCanvas`, `RaAddNodeDropup`, the remaining dialogs and all panels. `WorkstationHeader` is removed after its parts have moved.

### Filter time and total delay

Asked for by the user on 2026-12-28, after the Go. These signatures, and those of the two subsections below, were written down as built; they had no plan review of their own. The user signed off "Filter time" and "Total delay" on 2026-12-29.

The status bar shows "Filter time" (computing time of one block) and "Total delay" (`#ra-voice-delay`). `GET /api/state` sends the total as `voice_delay_ms`; the usage-profile dialog reads the same value from `GET /api/state` (`GET /api/profiles` returns only the choices and saved answer).

Total = microphone + filters + computing time of one block + virtual input. It is 0.0, shown as a dash, while no sound runs or the wires are incomplete.

- Microphone: what the stream reports, but at least one block at the microphone's own rate.
- Filters: delay samples of the enabled nodes of the running plan, divided by the sample rate. A node the fault breaker switched off counts only if it keeps its delay (Speech Gate).
- Virtual input: `fill_ms` + `device_latency_ms` while it streams, else 0.

Changed by Task 21-007, so the table and the rule for the filters are as built before it: `ChainDelayReporter` was replaced by `NodeDelayEstimator`; it is `VoiceDelayReporter(estimator: NodeDelayEstimator, engine, telemetry)` with `m_get_rows` and `m_get_state_fields` instead of `m_get_total_ms`; `EngineControlController(get_voice_delays=...)` replaces `get_voice_delay_ms`; `m_keeps_delay_when_tripped` and `Aec_Held_Db` are gone, and so is the public `m_input_stream` (now `AudioEngineService.m_get_input_latency_ms`).

| Class or file | Signatures and constants |
|---|---|
| `VoiceDelayReporter` (new, `src/app`) | `US_PER_MS = 1000.0`; `__init__(chain: ChainDelayReporter, engine: AudioEngineService, telemetry: ITelemetryPacketSource)`; `c_IsValidMs(value: float) -> bool`; `m_get_total_ms() -> ServiceResult[float]` |
| `ChainDelayReporter` | `m_get_delay_ms() -> ServiceResult[float \| None]` (`None` without a complete path; error on plan/store failure) |
| `IManagedAudioStream`, `SoundDeviceManagedStream` | `m_get_latency_ms() -> float` |
| `AudioEngineService` | public `m_input_stream: IManagedAudioStream \| None` |
| `HardwareOutputStreamService` | the output status has `device_latency_ms` (`MasterOutputConstants.KEY_DEVICE_LATENCY_MS`) |
| `ApiResponseKeys` | `VOICE_DELAY_MS = "voice_delay_ms"` |
| `EngineControlController` | new optional parameter `get_voice_delay_ms: Callable[[], ServiceResult[float]] \| None = None` |
| `ProfileController`, `SettingsApiWiring.s_Register` | `ProfileController(service, write_lock=None)` and `SettingsApiWiring.s_Register(..., write_lock)` carry no delay callback; the profile dialog reads `voice_delay_ms` from `GET /api/state` |
| `ILatencyReportingNode` | `m_keeps_delay_when_tripped() -> bool`, default False; `SpeechGateNode` returns True |
| `EchoCancellationNode` | now an `ILatencyReportingNode`: `m_get_latency_samples() -> int` (128 sample hop FIFO when used, plus the STFT overlap; 0 while the sound passes through) |
| `SpectralPostFilterService` | `m_get_latency_samples(aec_in_use: bool) -> int` |
| `aec/echo_cancellation_node/utils.py` | `Aec_Held_Db(pbfdaf, post, aec_on, derev_on) -> tuple[float, float]` |
| `workstation/statsView.ts` | `voiceDelayText(value: unknown): string`; the text is kept in `bridge.voiceDelayText` |

### Settings folder that cannot be read

`SettingsFolderMigrator`: `c_HasSettings(folder: Path) -> bool` raises `OSError` when it cannot tell; `c_OldHasSettings(folder: Path) -> bool` checks whether `old_dir` has readable settings to preserve; `c_PathExists(path: Path) -> bool` checks target existence via `lstat`; `c_IsFile(path: Path) -> bool` checks regular files. An unreadable folder or file is an error, except an unreadable old folder when the new one has settings of its own; `LaunchStorageFactory` falls back to the old folder only when `s_Migrate` returns an error with `data=True`. Its other methods are `c_Mark(new_dir: Path) -> ServiceResult[bool]`, `c_Warn(copied: bool, message: str) -> ServiceResult[bool]`, `c_Remove(files: list[Path]) -> list[str]` and `c_FilesInOrder(folder: Path) -> list[Path]`.

### Layout and dialog changes from the merge review

| File | Contents |
|---|---|
| `constants/windowLayout.ts` | `TIGHT_STATS_BELOW = 670`, `SPLIT_COMPARE_BELOW = 790`, `COMPARE_NARROW_BELOW = 1200` |
| `workstation/windowLayout.ts` | `isTightStats` (Stats tiles, class `is-tight`), `isNarrowCompare` (Compare, class `is-narrow`), `isSplitCompare` (Compare Sound/Details tabs, class `is-split`) |
| `workstation/wsPopup.ts` | `closeReplacedNodePopup(): boolean` (profile, preset, import and reset close a waiting node dialog, which sends nothing); `refillNodePopup(): boolean` (after a restart); `adoptDetailLevel(mode: ConfigMode): boolean`; `adoptInputDevice(newMic: string \| null): boolean` |
| `workstation/chipLabel.ts` | `interface ChipLabelParts { name: string; detail: string }`; `splitChipLabel(text: string): ChipLabelParts` |
| `constants/clarifications.ts` | help text `gate_auto_floor` |

### Context menu (provisional)

Plain look from the existing dropdown styles. It closes on Escape, on a click elsewhere, when the canvas scrolls and when the view changes, stays inside the window and works with the arrow keys.

| Right click on | Actions |
|---|---|
| A node | Open settings, Turn off / Turn on, Add to monitor / Remove from monitor, Disconnect, Remove |
| Empty canvas | Add node, Auto-Arrange, Reset Wires |

- Every action calls the existing function (`openNodePopup`, `toggleGeneralMonitorNode`, `removeEdge`, `removeNode`, `autoArrangeNodes`, `resetDefaultWiring`). New in `wsGraph.ts`: `setNodeBypassed(id: NodeId, bypassed: boolean): Promise<void>`, saved the same way as from the dialog, and `disconnectNode(id: NodeId): void`.
- Remove is missing on Mic Input and Virtual Output. Nodes locked by the test environment have no menu.
- The menu replaces the x button on the cards.
- Text fields keep the browser's own menu.

### Test environment bar

Shown only when the server runs with `--test-env` (`environment.implemented_only`). It sits above the app window and holds everything a normal user must never see: window size buttons, simulated PC buttons, and the Preset, Mode, PC and test-environment pills. Ids and handlers stay the same.

### Stats sources

| Tile | Large value | Rows |
|---|---|---|
| Mic input | input `peak_dbfs` | `rms_dbfs`, `dc_offset_est`, gate `ambient_floor_dbfs` |
| Virtual output | output `headroom_db` | `peak_dbfs`, `rms_dbfs` |
| Stream | output routing `underruns` | `fill_ms`, `drift_ppm` |
| Echo cancellation | `erle_db` | `loopback_dbfs`, `howl_bins_suppressed`, `dereverb_reduction_db` |
| Compressor | `whisper_boost_db` | `gain_reduction_db`, `momentary_lufs` |
| Limiter | `gain_reduction_db` | `input_true_peak_dbtp`, `output_true_peak_dbtp` |

A tile whose node is removed, bypassed or offline shows a dash with the reason, never an invented number; echo cancellation with nothing to work on shows "Idle".

## 5. Risks

| Risk | Handling |
|---|---|
| Saved card positions are about 220 px apart, so 240 px cards would overlap | Settings schema 8 to 9. Saved layouts are spread by the growth of the cards. One that would overlap or not fit 1200 px goes on the design's grid (columns 57/340/623/906, rows 40/234/428) in signal order. The usage-profile chain places change too |
| Wires are measured from the screen, and a hidden tab measures as zero | The graph stays mounted, skips drawing while hidden and redraws when shown |
| Compare uses Space, A, B, T and L | The keys work only while Compare is open and never while typing in a field |
| Compare playback and live monitoring now share one page | Leaving Compare stops its playback; the monitor behaves as before |
| Unsaved Settings changes when switching tabs | Changed fields stay until OK or Cancel, the others are reloaded; Escape still cancels |
| The smallest window is 720 x 480 | Every screen is checked at 720 x 480, 1200 x 800 and 1600 x 900 |
| Other branches still use the old settings folder | Settings changed there after the first start do not carry over |
| Sub-tabs could drop unsaved edits | They only switch what is shown; edits stay in the dialog's working copy |

## 6. Rename

The name changes everywhere. **Simply Voice** in text, **SimplyVoice** where a space cannot be used, and the usual spelling where a format has its own rules.

| Where | Old | New |
|---|---|---|
| Titles, messages, documentation | ResonantAudio | Simply Voice |
| Settings folder, thread names | `ResonantAudio...` | `SimplyVoice...` |
| Environment variables | `RESONANT_AUDIO_CONFIG_DIR`, `RESONANT_AUDIO_DEBUG_DIR` | `SIMPLY_VOICE_CONFIG_DIR`, `SIMPLY_VOICE_DEBUG_DIR` |
| Python and npm packages, Docker image | `resonant-audio`, `resonant-audio-frontend`, `@resonant/*` | `simply-voice`, `simply-voice-frontend`, `@simply-voice/*` |
| Export file and its marker | `resonantaudio-settings` | `simplyvoice-settings` |

Nobody may lose data:

- **Settings folder:** `SettingsFolderMigrator.s_Migrate(old_dir: Path, new_dir: Path) -> ServiceResult[bool]` runs at start. When the new folder holds no settings and the old one does, it copies every file: settings, backup, equalizer presets (part of the settings), kept older versions and set-aside files. The old folder is only read, never changed or deleted. If copying fails, the app uses the old folder for that run and says so; the next start tries again. The normal and the test environment settings are copied separately, each on its first start. A marker file in the new folder records that it has happened, so deleting the settings there resets the app instead of fetching the old ones again. A folder chosen with `--config-dir` or a variable is left alone. To copy again, delete the new folder and start the app.
- **Environment variables:** the old names still work when the new one is not set. Without this, an isolated test run that uses the old name would write into the real settings.
- **Old exports:** import never looks at the marker, so exports from every earlier version still import.
- **Browser choices** (equalizer spectrum on or off) keep their storage names.
- **Docker volumes** `resonant-config*` and `resonant-recordings` keep their names, because a renamed volume starts empty. The old port variables still work.
- **Inworld installs** keep their marker file `resonant-inworld.json`, so an installed model is not downloaded again.

Not touched:

- **`ra-` in element ids and CSS classes.** About 2,350 lines use it, and the brief says to keep element ids.
- **Records of the past:** older CHANGELOG entries, release notes, reviews, `docs/plans/_legacy`, `design/mockup_legacy`. The other plans use the new names, because the docs deck links them to the code.
- **Local folder and GitHub repository.** They are called "Audio pipeline software", not ResonantAudio.

## 7. Order of work

Each step is one or more small signed commits. Code, docs and the generated deck are committed separately.

1. Plan data for the docs deck (done).
2. Rename: settings folder and variables first, then the visible name, then the docs (done).
3. Shared colours, fonts, controls and dialog frame (done).
4. App shell: tabs, status bar, title bar, test environment bar (done).
5. Graph view, context menu and settings schema 9 (done).
6. Add node menu, help, messages, virtual input, import report and profile dialogs (done).
7. Stats (done).
8. Settings (done).
9. Node dialogs, one at a time: Mic Input, Noise Gate, Echo Cancellation, High-Pass, Speech Gate, AI Denoise, Compressor, Limiter, Virtual Output, ANC Input, ANC Filter, Graphic EQ (done).
10. Compare (done).
11. Remove unused styles and update the docs (done).

## 8. Checks

- **After every screen:** run the app on its own port with its own settings folder, with and without the test environment, compare each tab with the design at the three window sizes, use every control, and confirm live values move and settings survive a reload.
- **Id check:** a script lists all element ids before and after. No id may be missing, except the x buttons' (they have none) and those of the old settings dialog frame and three decorative dots (`top-bar-hw-dot`, `top-bar-mode-dot`, `dsp-health-dot`).
- **New tests:** `parseAppHash`, `NODE_SUB_TABS`, `buildStatsTiles`, `menuItemsFor`, schema 8 to 9 migration, settings folder migration (first start, later starts, failed copy, stop halfway, chosen folder), old variable names, import of an old export, game warning colours, total delay (buffers, computing time, filters, tripped nodes, echo cancellation), unreadable settings folders, replaced node dialogs, and the layout rules of section 4.
- **Manual tests (later, by the user):** `MANUAL_TESTING_PLAN.md` Test Case 32.
- **Before hand-over:** ruff, pyrefly, architecture tests, full pytest, docs check, and frontend standards, typecheck, tests and build.

## 9. Decisions (user, 2026-12-26)

1. The name is "Simply Voice", with a capital V.
2. The rename is complete. Where spaces are not allowed: "SimplyVoice".
3. The Preset, Mode and PC pills are testing tools. Users never see them outside the test environment.
4. The window size bar appears only in the test environment.
5. Nodes are removed through a right-click menu. A provisional menu with basic actions comes first; the user designs the final one later.

## 10. Decisions (user, 2026-12-28)

Also listed in `docs/reviews/m_gui_merge_readiness_review.md`.

6. A filled headphone button keeps meaning that the node is heard.
7. The app's own sentence of the Advanced notice in Settings stays.
8. Roboto Mono is the only font, instead of the fonts of the design.
9. Tab keeps switching A/B in Compare (superseded during PR #7 review H-03: switched to `T` so `Tab` preserves keyboard focus navigation across the shared tabbed workstation).
10. The computing time is called "Filter time", and "Total delay" stands beside it.
11. Every name on Stats has a tooltip.
12. A loaded state must not change the tab of an open node dialog.
13. The equalizer sliders look like all other sliders (replaces the thin track of 2026-12-23).
