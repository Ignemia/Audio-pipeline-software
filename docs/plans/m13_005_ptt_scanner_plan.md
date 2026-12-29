# M13 Plan v1.1: Push-to-Talk Scanner: Local Labeled Recordings

> **Status: deferred (user, 2026-12-19).** Built in the last prototype stage together with user customisation and CNN training. Section 9 D9-D12 record the user's new requirements (standalone app, 4 h limit, hourly notice, %LOCALAPPDATA% storage); they replace the in-app parts of v1.0.
> **Interactive view**: docs deck `docs/plans/index.html#/milestone?m=m13&tab=plan` (data: `docs/deck_data/plans/m13_t13005.json`).
> **Research**: [GetAsyncKeyState](https://learn.microsoft.com/windows/win32/api/winuser/nf-winuser-getasynckeystate) (one key, works without focus, blocked by UIPI), [Chronset](https://link.springer.com/10.3758/s13428-016-0830-1) (speech onsets still need human checks). No published dataset with push-to-talk press labels was found, so press-to-speech delays must be measured on our own clips.

## 0. Requirement Recap
User request (2026-12-17): a push-to-talk scanner. People select their push-to-talk key, the app listens for that press, records from 10 s before the press to 10 s after it, and labels when the key was pressed. The clips serve network training and the initial setup. Gathering is local only. Data is sent only when the user clicks "submit labeled audio recording for better speech detection, categorization and preset optimization".

Why the existing parts are not enough: the A/B recorder starts by hand and has no lead-in, and the debug capture needs `--telemetry` and has no labels.

## 1. Execution & Threading Model
- Audio thread: `AudioTapFanOut` forwards the raw block to `RawPreRollTap`, which copies it into a preallocated ring. No allocation, no lock, no file access.
- Scanner thread (daemon, only while the scanner is on): polls the key every 5 ms, moves audio from the ring into the open clip, and saves finished clips.
- HTTP threads: read state, change the key, edit labels, delete, build a submission.
- A press time is mapped to a sample through the timestamp of each audio block. Expected accuracy is one audio block plus 5 ms.

## 2. File Inventory (one class per directory)
| Class | Kind | Change | Layer | File |
|---|---|---|---|---|
| `IAudioTapSink` | interface | **existing** | dsp_core | `src/dsp_core/i_audio_tap_sink/i_audio_tap_sink.py` |
| `AudioTapFanOut` | class | **existing** | dsp_graph | `src/dsp_graph/audio_tap_fan_out/audio_tap_fan_out.py` |
| `PttScannerConstants` | class | **new** | labeling | `src/labeling/ptt_scanner_constants/ptt_scanner_constants.py` |
| `PttKeyCatalog` | class | **new** | labeling | `src/labeling/ptt_key_catalog/ptt_key_catalog.py` |
| `PttKey` | class | **new** | labeling | `src/labeling/ptt_key/ptt_key.py` |
| `IKeyStateProvider` | interface | **new** | labeling | `src/labeling/i_key_state_provider/i_key_state_provider.py` |
| `WindowsKeyStateProvider` | class | **new** | labeling | `src/labeling/windows_key_state_provider/windows_key_state_provider.py` |
| `PttKeyWatcher` | class | **new** | labeling | `src/labeling/ptt_key_watcher/ptt_key_watcher.py` |
| `RawPreRollTap` | class | **new** | labeling | `src/labeling/raw_pre_roll_tap/raw_pre_roll_tap.py` |
| `PttClipRecorder` | class | **new** | labeling | `src/labeling/ptt_clip_recorder/ptt_clip_recorder.py` |
| `LabeledClipManifest` | class | **new** | labeling | `src/labeling/labeled_clip_manifest/labeled_clip_manifest.py` |
| `LabeledClipStore` | class | **new** | labeling | `src/labeling/labeled_clip_store/labeled_clip_store.py` |
| `SubmissionPackager` | class | **new** | labeling | `src/labeling/submission_packager/submission_packager.py` |
| `PttScannerService` | class | **new** | labeling | `src/labeling/ptt_scanner_service/ptt_scanner_service.py` |
| `SetupAdvisor` | class | **new** | labeling | `src/labeling/setup_advisor/setup_advisor.py` |
| `PttScannerController` | class | **new** | api | `src/api/ptt_scanner_controller/ptt_scanner_controller.py` |
| `PttScannerPage` | class | **new** | webapp | `frontend/webapp/src/components/PttScannerPage.vue` |
| `PttScannerApi` | class | **new** | webapp | `frontend/webapp/src/workstation/pttScannerApi.ts` |
| `DatasetManifest` | class | **edit** | vad_training | `tools/vad_training/dataset_manifest/dataset_manifest.py` |

## 3. Class Diagram
```mermaid
classDiagram
  class IAudioTapSink
  class AudioTapFanOut
  class PttScannerConstants
  class PttKeyCatalog
  class PttKey
  class IKeyStateProvider
  class WindowsKeyStateProvider
  class PttKeyWatcher
  class RawPreRollTap
  class PttClipRecorder
  class LabeledClipManifest
  class LabeledClipStore
  class SubmissionPackager
  class PttScannerService
  class SetupAdvisor
  class PttScannerController
  class PttScannerPage
  class PttScannerApi
  class DatasetManifest
  AudioTapFanOut <|.. IAudioTapSink
  AudioTapFanOut ..> RawPreRollTap
  RawPreRollTap <|.. IAudioTapSink
  WindowsKeyStateProvider <|.. IKeyStateProvider
  PttKeyWatcher ..> IKeyStateProvider
  PttKeyWatcher ..> PttKey
  PttKeyCatalog ..> PttKey
  PttScannerService *-- PttKeyWatcher
  PttScannerService *-- RawPreRollTap
  PttScannerService *-- PttClipRecorder
  PttScannerService ..> PttScannerConstants
  PttClipRecorder ..> LabeledClipStore
  PttClipRecorder ..> RawPreRollTap
  LabeledClipStore ..> LabeledClipManifest
  PttScannerController ..> PttScannerService
  PttScannerController ..> PttKeyCatalog
  PttScannerController ..> LabeledClipStore
  PttScannerController ..> SubmissionPackager
  SubmissionPackager ..> LabeledClipStore
  SetupAdvisor ..> LabeledClipManifest
  PttScannerPage ..> PttScannerApi
  PttScannerApi ..> PttScannerController
  DatasetManifest ..> LabeledClipManifest
```

## 4. Signatures

### `IAudioTapSink` (existing, dsp_core)
Audio-thread sink; the raw microphone block is already offered to it before any filter.


### `AudioTapFanOut` (existing, dsp_graph)
Built since M15: offers every block to the armed listeners. The scanner adds its tap as one more (`AudioPipelineService.m_add_tap_sink`), so the debug capture keeps working.

- `m_add_sink(sink: IAudioTapSink) -> bool`: Add a listener; False when it is already there.
- `m_remove_sink(sink: IAudioTapSink) -> bool`: Remove a listener; False when it is not there.
- `m_is_armed() -> bool`: True when at least one listener is armed.
- `m_offer(tap_id: str, block: np.ndarray) -> bool`: Pass the block on.

### `PttScannerConstants` (new, labeling)
PRE_ROLL_S 10, POST_ROLL_S 10, POLL_MS 5, MAX_PRESS_S 300, MAX_STORE_BYTES 2 GB, routes and texts.


### `PttKeyCatalog` (new, labeling)
Maps a browser KeyboardEvent.code or mouse button to the Windows virtual key and a display name.

- `s_Resolve(code: str) -> ServiceResult[PttKey]`: Known key or INVALID_PARAMETER.
- `s_IsAllowed(key: PttKey) -> bool`: Refuse keys that would record constantly (Space, Enter, letters need a confirmation).

### `PttKey` (new, labeling)
Immutable key: browser code, virtual key, label.


### `IKeyStateProvider` (new, labeling)
Reads the state of one given key.

- `m_is_supported() -> ServiceResult[bool]`: False with a reason on unsupported systems.
- `m_is_pressed(virtual_key: int) -> bool`: Current state of that key only.

### `WindowsKeyStateProvider` (new, labeling)
ctypes GetAsyncKeyState for the chosen key only. No keyboard hook, no other key is ever read.

- `m_is_pressed(virtual_key: int) -> bool`: High-order bit of GetAsyncKeyState.

### `PttKeyWatcher` (new, labeling)
Daemon thread polling the chosen key every 5 ms while the scanner is on; reports press and release times.

- `m_start(key: PttKey) -> ServiceResult[bool]`: Start watching one key.
- `m_stop() -> bool`: Stop and join.
- `m_poll_once() -> PttEdge | None`: One debounced edge.

### `RawPreRollTap` (new, labeling)
IAudioTapSink keeping the last 10 s of raw microphone audio in a preallocated ring, with a timestamp per block to place key presses on samples.

- `m_offer(tap_id: str, block: np.ndarray) -> bool`: Audio thread: copy only.
- `m_sample_at(time_ns: int) -> int`: Absolute sample index of a moment.
- `m_read_from(start_sample: int, out: np.ndarray) -> int`: Scanner thread: copy out new samples.

### `PttClipRecorder` (new, labeling)
State machine ARMED -> PRESSED -> POST_ROLL -> saved. A new press during the 10 s after a release extends the same clip with a second labeled interval.

- `m_on_edge(edge: PttEdge) -> bool`: Press or release.
- `m_tick() -> ServiceResult[bool]`: Move audio from the ring to the open clip and finish it when due.
- `m_abort() -> bool`: Engine stop or device change: keep what is valid, mark it truncated.

### `LabeledClipManifest` (new, labeling)
JSON written next to the WAV: ptt_segments, optional human-checked speech_segments, vocal style, sample rate, app version, truncated flag. No device name, no user name, no key name.


### `LabeledClipStore` (new, labeling)
Owns the local folder labeled_recordings/ (git-ignored): atomic save, list, audio path, label edit, delete one, delete all, size limit. When full it stops recording and says so; it never deletes on its own.

- `m_save(audio: np.ndarray, manifest: LabeledClipManifest) -> ServiceResult[str]`: WAV plus JSON, atomically.
- `m_list() -> list[LabeledClipManifest]`: Newest first.
- `m_update_labels(clip_id: str, labels: dict[str, object]) -> ServiceResult[bool]`: Human-checked segments and style.
- `m_delete(clip_id: str) -> ServiceResult[bool]`: One clip.
- `m_delete_all() -> int`: Everything.

### `SubmissionPackager` (new, labeling)
Builds a zip of the clips the user ticked plus the consent record (text version, licence, time). Called only by the submit route.

- `m_build(clip_ids: list[str], consent: dict[str, object]) -> ServiceResult[Path]`: ERROR without an explicit consent flag.

### `PttScannerService` (new, labeling)
Owns watcher, tap and recorder; off by default; state for the UI.

- `m_enable(key: PttKey) -> ServiceResult[bool]`: Needs a running engine and a supported system.
- `m_disable() -> bool`: Stop listening and drop the 10 s buffer.
- `m_get_status_dict() -> dict[str, object]`: off / armed / recording, key label, clips, bytes, last error.

### `SetupAdvisor` (new, labeling)
Stage B: measures the labeled clips and proposes settings; nothing is applied without a click.

- `m_propose(clips: list[LabeledClipManifest]) -> ServiceResult[dict[str, object]]`: Noise floor outside presses, speech level inside, press-to-speech delay -> minLevelDb, gate threshold, lookahead, preset.

### `PttScannerController` (new, api)
REST routes below /api/ptt-scanner, all behind HostOriginGuard.

- `m_get_status(params, payload) -> ServiceResult[dict[str, object]]`: GET /api/ptt-scanner/status.
- `m_put_config(params, payload) -> ServiceResult[dict[str, object]]`: PUT /api/ptt-scanner/config (key, enabled).
- `m_get_clips(params, payload) -> ServiceResult[dict[str, object]]`: GET /api/ptt-scanner/clips.
- `m_put_clip(params, payload) -> ServiceResult[dict[str, object]]`: PUT /api/ptt-scanner/clips/<clip_id> (labels).
- `m_delete_clip(params, payload) -> ServiceResult[dict[str, object]]`: DELETE one clip, or all with clip_id 'all'.
- `m_post_submit(params, payload) -> ServiceResult[dict[str, object]]`: POST /api/ptt-scanner/submit (clip ids + consent).

### `PttScannerPage` (new, webapp)
Key picker, on/off switch with a visible recording sign, clip list with timeline, playback, label check, delete, submit.


### `PttScannerApi` (new, webapp)
Reactive state and calls of the scanner page.


### `DatasetManifest` (edit, vad_training)
Imports submitted clips with their licence, style and labels.

- `m_add_labeled_clips(folder: Path) -> ServiceResult[int]`: Read WAV + JSON pairs.

## 5. Constants & Parameters
| Constant | Value | Rationale |
|---|---|---|
| PRE_ROLL_S | 10 | user request |
| POST_ROLL_S | 10, from the release (O2) | user request |
| POLL_MS | 5 | well below human press accuracy |
| MAX_PRESS_S | 300 | a stuck or toggled key must not fill the disk |
| MAX_STORE_BYTES | 2 GB | about 200 clips per GB at 25 s, 48 kHz, float32 |

## 6. Sequence: One push-to-talk press becomes a labeled clip
```mermaid
sequenceDiagram
  participant PttKeyWatcher
  participant PttClipRecorder
  participant RawPreRollTap
  participant LabeledClipStore
  PttKeyWatcher->>PttClipRecorder: press (time)
  PttClipRecorder->>RawPreRollTap: copy the 10 s before the press
  PttKeyWatcher->>PttClipRecorder: release (time)
  PttClipRecorder->>RawPreRollTap: keep copying for 10 s after the release
  PttClipRecorder->>LabeledClipStore: save WAV + labels (local)
```

## 6. Sequence: Submitting is always an explicit click
```mermaid
sequenceDiagram
  participant PttScannerPage
  participant PttScannerApi
  participant PttScannerController
  participant SubmissionPackager
  PttScannerPage->>PttScannerApi: tick clips, read consent, click submit
  PttScannerApi->>PttScannerController: POST /api/ptt-scanner/submit
  PttScannerController->>SubmissionPackager: m_build(clip_ids, consent)
  SubmissionPackager->>PttScannerController: package (destination: O1)
```

## 7. Implementation Steps (bottom-up; gate after every step)
| Step | Title | Layer | Files | Gate |
|---|---|---|---|---|
| S1 | Key catalog, key state provider and watcher | labeling | `src/labeling/ptt_key_catalog/ptt_key_catalog.py`, `src/labeling/windows_key_state_provider/windows_key_state_provider.py`, `src/labeling/ptt_key_watcher/ptt_key_watcher.py` | `pytest tests/test_labeling -q` |
| S2 | 10 s raw pre-roll on the built tap fan-out | dsp_graph/labeling | `src/labeling/raw_pre_roll_tap/raw_pre_roll_tap.py` | `pytest tests/test_labeling tests/test_dsp_graph tests/test_diagnostics -q` |
| S3 | Clip recorder, manifest, local store | labeling | `src/labeling/ptt_clip_recorder/ptt_clip_recorder.py`, `src/labeling/labeled_clip_manifest/labeled_clip_manifest.py`, `src/labeling/labeled_clip_store/labeled_clip_store.py` | `pytest tests/test_labeling -q` |
| S4 | Service, REST routes, wiring | labeling/api | `src/labeling/ptt_scanner_service/ptt_scanner_service.py`, `src/api/ptt_scanner_controller/ptt_scanner_controller.py` | `pytest tests/test_api/test_ptt_scanner_api.py tests/integration/test_ptt_scanner_integration.py -q` |
| S5 | Scanner page in the webapp | webapp | `frontend/webapp/src/components/PttScannerPage.vue`, `frontend/webapp/src/workstation/pttScannerApi.ts` | `npm run check:standards; npm run typecheck; npm run build (in frontend/)` |
| S6 | Submit (destination by O1) and training import | labeling/tools | `src/labeling/submission_packager/submission_packager.py`, `tools/vad_training/dataset_manifest/dataset_manifest.py` | `pytest tests/test_labeling/test_submission_packager.py tests/test_tools -q` |
| S7 | Stage B: setup assistant with setting proposals (O3) | labeling/webapp | `src/labeling/setup_advisor/setup_advisor.py` | `pytest tests/test_labeling/test_setup_advisor.py -q` |

## 8. TDD Test Contract (none written yet; tests come before the code)
| Id | File | Test | Verifies | Threshold | Status |
|---|---|---|---|---|---|
| T-13005-01 | `tests/test_labeling/test_ptt_key_watcher.py` | `test_only_the_selected_key_is_ever_read` | The provider is asked for the chosen virtual key and no other. |  | pending |
| T-13005-02 | `tests/test_labeling/test_ptt_key_watcher.py` | `test_press_and_release_times` | Edges carry the press and release moment; contact bounce is ignored. | <= 10 ms | pending |
| T-13005-03 | `tests/test_labeling/test_raw_pre_roll_tap.py` | `test_tap_never_allocates_and_maps_time_to_samples` | Audio-thread path is copy-only; a timestamp maps to the right sample across block sizes. | <= 1 block | pending |
| T-13005-04 | `tests/test_labeling/test_ptt_clip_recorder.py` | `test_clip_covers_ten_seconds_before_and_after` | Clip = 10 s + press + 10 s; labels match an impulse placed at the press. | +-20 ms | pending |
| T-13005-05 | `tests/test_labeling/test_ptt_clip_recorder.py` | `test_second_press_extends_the_same_clip` | Overlapping presses give one clip with two labeled intervals and no duplicated audio. |  | pending |
| T-13005-06 | `tests/test_labeling/test_ptt_clip_recorder.py` | `test_early_press_long_press_and_engine_stop` | Less than 10 s of history, the 5 min limit and an engine stop give a valid clip marked truncated. |  | pending |
| T-13005-07 | `tests/test_labeling/test_labeled_clip_store.py` | `test_store_is_atomic_bounded_and_never_deletes_by_itself` | Atomic save, full store stops recording, delete one and delete all, no path traversal. |  | pending |
| T-13005-08 | `tests/test_labeling/test_labeled_clip_manifest.py` | `test_manifest_has_no_personal_metadata` | No device, user, host or key name; ptt_segments are never written as speech_segments. |  | pending |
| T-13005-09 | `tests/test_labeling/test_submission_packager.py` | `test_no_package_without_consent` | Without the consent flag nothing is built; only ticked clips are included. |  | pending |
| T-13005-10 | `tests/architecture/test_labeling_privacy.py` | `test_labeling_code_has_no_network_access` | No socket, http or urllib import in src/labeling outside the submitter. |  | pending |
| T-13005-11 | `tests/test_api/test_ptt_scanner_api.py` | `test_off_by_default_guarded_and_validated` | Scanner is off at start, foreign Host/Origin gets 403, bad keys get 400. |  | pending |
| T-13005-12 | `tests/integration/test_ptt_scanner_integration.py` | `test_press_during_live_engine_saves_one_labeled_clip` | Mock microphone plus scripted key: WAV and labels land in the folder, the debug capture still works. |  | pending |
| T-13005-13 | `tests/test_labeling/test_setup_advisor.py` | `test_proposals_follow_measured_levels` | Stage B: known noise and speech levels give the expected proposal; too few clips give no proposal. |  | pending |
| T-13005-14 | `MANUAL_TESTING_PLAN.md` | `Push-to-talk scanner with a real key and a game in focus` (test case: next free number) | Manual: key works while another app has focus, clip timing by ear, delete, submit. |  | pending |

## 9. Decisions & Open Questions
- **D1**: Nothing leaves the machine without a click on the button labeled exactly: "submit labeled audio recording for better speech detection, categorization and preset optimization" (user, 20261217-005). No background upload, no reminder, no telemetry about clips.
- **D2**: Off by default and off again after every app start. While it is on, the workstation shows a permanent sign, because the 10 s before a press also contain what was said without pressing the key, including other people in the room.
- **D3**: Only the chosen key is read (GetAsyncKeyState polling, 5 ms). No keyboard hook and no raw input, so the app never sees other keys. The key is picked inside the browser page, not system-wide.
- **D4**: Raw microphone audio is recorded before any filter, mono at the engine rate, because training and presets must not depend on the current filter settings.
- **D5**: A push-to-talk interval is stored as ptt_segments, not as speech. People press before they speak, pause while pressing, and may talk without pressing. Training uses it as a hint: the Silero teacher or a human check inside the interval gives the speech label, and audio outside it is never used as certain non-speech.
- **D6**: A press during the 10 s after a release extends the same clip. A press within the first 10 s of listening gives a shorter lead-in. One press is limited to 5 min.
- **D7**: Clips stay in labeled_recordings/ (git-ignored) until the user deletes them. At 2 GB the scanner stops and says so instead of deleting old clips.
- **D8**: Windows first. Linux and Docker report 'not supported' in the page. The app cannot read the key while an app running as administrator has focus, unless it runs as administrator too (UIPI); the page says so.
- **O1**: OPEN (user): where does a submission go? Proposed: the button builds a zip and saves it for the user to send, because no server exists. Alternative: upload over HTTPS to a server you host; then you must provide the address, storage and a way to delete a submission.
- **O2**: OPEN (user): does '10 seconds after' count from the release or from the press? Proposed: from the release, so long presses are complete.
- **O3**: OPEN (user): build the setup assistant (S7) in the same go or after the recorder has proved itself on real clips? Proposed: after, because its rules need real clips to be tuned.
- **O4**: OPEN (user): licence of submitted clips. Release weights may only use CC0 or CC BY data (13-002 D4). Proposed: CC0, stated in the consent text, because CC BY would need a name for every speaker.
- **D9**: User 2026-12-19: the scanner is a standalone application that the main app starts; the in-app page and REST routes of v1.0 are replaced by the launch button and the scanner's own window.
- **D10**: User 2026-12-19: one scanner session runs for at most 4 hours, then stops by itself. Every hour it notifies the user that it is still running; the user can hide that notice permanently.
- **D11**: User 2026-12-19: storage is shared at %LOCALAPPDATA%/<appname>/labeled-recordings/<timestamp-directory>/ with recording.mp4 and a .jsonl label file (replaces labeled_recordings/ in the repo, D7).
- **D12**: User 2026-12-19: not implemented now; it is built in the last prototype stage together with user customisation and CNN training.
- **O5**: OPEN (ask when the task starts): MP4 usually holds lossy AAC; training and label timing prefer lossless audio (FLAC or WAV). Keep MP4 with a lossless codec, or switch the file type?

## 10. Risks
- Recording people who did not agree: the page explains the 10 s lead-in before the first use, shows a permanent sign while listening, and offers delete and playback before any submission.
- Anti-cheat software may dislike programs that read keys. Polling one key is the least intrusive way, but it must be tried with real games (the manual test case above).
- Press labels are weak speech labels (D5). Wrong use in training would teach the network to ignore real speech.
- The debug capture and the scanner share the tap; T-13005-12 covers both running together.

## 11. Sync After Implementation
Regenerate the deck, update `DSP_SPECIFICATION.md`, `GUI_SPECIFICATION.md`, `ARCHITECTURE.md`, `MANUAL_TESTING_PLAN.md` (test case with the next free number), `POC_DEVELOPMENT_PLAN.md` and `CHANGELOG.md`.
