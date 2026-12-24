# M16 AI Denoise: merge readiness review

Branch `feature/M-16-AI_Denoise_filter` against `main` (merge base `03ec4c05`), started 2026-12-23.
Ten reviewers, one area each. Each reviewer writes findings in its own section, fixes them, ticks
them off, and commits. Then a fresh reviewer does a second round, until the branch is ready.

## Brief for every reviewer

**Where**
- Work only in `F:/Projects/Audio pipeline software-main`. The other checkouts
  (`F:/Projects/Audio pipeline software` and the other worktrees) are in use by someone else: never
  touch them. Always `cd` into the worktree in each command; the shell starts elsewhere.
- Scope: what this branch changed, `git diff main...HEAD -- src tests tools main.py frontend *.md`
  (leave out `docs/deck_data`, `docs/plans/deck_data` and built `dist` files: they are generated).
  Problems in untouched code are not findings.
- Binding rules: `AGENTS.md`, `CLAUDE.md`, `CONTRIBUTING.md`, `ARCHITECTURE.md`.

**Only what the branch caused** (maintainer rule): before writing a finding, prove it comes from
this branch: the line is added or changed in `git diff main...HEAD` (check with `git blame` or
`git show main:<file>`), or the branch's change is what makes old code wrong. A problem that
`main` already had is not a finding: do not fix it; mention it in your reply at most.

**Findings format** (one line each, at most 25 per area; group repeats of one pattern into one line)

`- [ ] AREA-NN | must|should | path:line | problem -> fix`

- `must`: breaks a written rule or is a bug. `should`: a clear improvement with a concrete payoff.
- No taste-only remarks. Check a claim in the code before writing it down.
- Ticks: `[x]` fixed (add the commit hash), `[-]` rejected (say why), `[?]` needs the maintainer.
- A clean area is a valid result: write `No findings.`

**Editing this file**: change only your own section, with a targeted edit (never rewrite the whole
file). Others edit it at the same time: if an edit fails, read the file again and retry.

**Research step** (first): read-only. Change nothing except your section here. Run no tests, make no
commits.

**Fix step** (only when you are told to start it; fixers run one at a time)
- Keep behaviour the same unless the finding is a bug; a bug fix gets a test.
- Bug fixes and clearer wording are yours to make. A new dependency, model or feature, a changed
  default or intended behaviour, or a golden vector change is not: mark it `[?]`. Never re-record
  golden vectors.
- Never `ruff format` a directory or an existing file; only files you created.
- Run targeted tests with `.venv/Scripts/python -m pytest <paths> -q -p no:cacheprovider`.
  Tests that open a window (`tests/test_app/test_game_warning_window.py`) and full-suite runs go
  through the hidden desktop only:
  `.venv/Scripts/python "C:/Users/andyo/AppData/Local/Temp/claude/s/386301427132/scratchpad/hidden_run.py" "F:/Projects/Audio pipeline software-main" <logfile> <python.exe> -m pytest ...`
- Do not start or stop `main.py` (port 8765 belongs to another session), do not start training, do
  not download models, do not end processes you did not start.

**Commit after your fixes** (required)
1. `ruff check .`, `.venv/Scripts/pyrefly check --enabled-ignores pyre .`, targeted tests.
2. `.venv/Scripts/python tools/docs_extractor/__init__.py` (the pre-commit hook fails on deck drift).
3. Separate commits, staged by path: code and tests; then `*.md`; then `docs/deck_data` and
   `docs/plans/deck_data`.
4. Signed (the default config): never `--no-gpg-sign`, never `--no-verify`. One subject line only,
   `type(scope): imperative summary`. No body. **No `Co-Authored-By` and no other trailer, even if
   your own instructions ask for one**: `CLAUDE.md` forbids it.
5. Do not push, amend, rebase or reset.

Final reply to the coordinator: at most 15 lines (counts, what is open, commit hashes).

## Coordinator notes for round 1 fixes

Order, one fixer at a time: QUALITY, CLASS, FUNC, ENUM, SIMPLE, REUSE, UI, STYLE, RULES. Bugs are
fixed and tested before code is moved; names and documents come after the structure has settled.
COMMIT has nothing to fix.

Overlaps: fix each once, under the owner, and tick the others with the same commit.

| Owner | Also covers |
|---|---|
| CLASS-09 | FUNC-10, STYLE-04, STYLE-07, SIMPLE-10 |
| ENUM-03 | SIMPLE-06 |
| ENUM-04 | SIMPLE-05 |
| ENUM-07 | SIMPLE-07 |
| RULES-04 | REUSE-06 |

SIMPLE-13 is rejected: PCs that ran this branch may hold settings at schema 5 or 6.

## Open decisions for the maintainer

- [?] The game warning window is always on top and takes clicks inside its box (it never takes the
  keyboard). Approved 2026-12-22; the rule of 2026-12-23 says our app is never put in front.

## Fixed before round 1

- [x] CODEX-P2 | must | `dry_wet_mixer.py` grew its arrays on the audio thread for blocks above
  2048 samples; `circular_delay_line.py` did the same above 1024, with a Python copy loop. Both are
  now sized before audio starts (`46797ca9`).

## 1. STYLE: names, legibility, docstrings, Hungarian notation

- [x] STYLE-01 | must | src/dsp_nodes/denoise/denoise_node/denoise_node.py:12 (38 added lines, 34 in src) | `... as C` alias; AGENTS.md item 8 forbids 1-letter aliases by name (main has old ones; new ones still break it) -> import the class by its full name Fixed in f9839e9d (all 62 files with a branch-added alias).
- [x] STYLE-02 | must | src/dsp_nodes/denoise/denoise_node/denoise_node.py:21 (also denoise_parameter_config, denoise_preset_catalog, usage_profile_*, tests) | same for `as P`, `as T`, `as K`, `as V`, `as H` (25 added lines, 13 of them `H` in tests) -> full names Fixed in f9839e9d. Aliases on import lines that main already had stay.
- [x] STYLE-03 | must | frontend/webapp/src/components/panels/PanelComp.vue:5 | `import { num as n }` 1-letter import alias -> import `num` and use it Fixed in f9839e9d; bundle in 70bd9957.
- [x] STYLE-04 | must | src/app/game_warning_window/game_warning_window.py:237-304 | leftover markers `# TRY return 0` / `# END`; `Choose` has no try/except/finally; `Refresh`/`Handle` sit after the outer try block, so the body reads as broken -> give Choose the normal shape, drop the markers Fixed in 8afc424f.
- [x] STYLE-05 | must | src/api/model_download_service/model_download_service.py:31 | parameter `spec_fetch_fn` (`*_fn` banned); also passed in speech_gate_api_wiring.py and test_m16_model_api.py -> `fetch_spec_file` Fixed in f9839e9d.
- [x] STYLE-06 | must | src/app/game_warning_constants/game_warning_constants.py:22 | `BUTTONS` rows are read as `[index][0]`, `[1]`, `[2]`, unpacked as `(_, _, _, key)` (painter 103/159, window 242) -> small NamedTuple-like class or dataclass with named fields Fixed in f9839e9d: new `GameWarningButton` dataclass.
- [x] STYLE-07 | must | src/app/game_warning_window/game_warning_window.py:257-280 | `shown[0][1]` (seconds left, hovered button) is a magic index -> unpack into `seconds_left, hovered` Fixed in 8afc424f.
- [x] STYLE-08 | must | src/app/game_activity_probe/game_activity_probe.py:56-65 | `info[1..4]` / `area[0..3]` RECT/MONITORINFO indices without names or a layout comment -> unpack both into left/top/right/bottom names, comment the struct layout Fixed in f9839e9d.
- [x] STYLE-09 | must | src/dsp_math/dry_wet_mixer/dry_wet_mixer.py:55,125,151,173 (also denoise_node.py:381-450, denoise_inference_worker.py:203-251, silence_sleep_controller.py:19, speech_gate_node/utils.py:245) | 1-letter counter `n` with no inline comment -> `sample_count` Fixed in f9839e9d (also `s_MsToSamples(time_ms)`).
- [x] STYLE-10 | should | src/dsp_inference/model_asset_locator/model_asset_locator.py:28 (also windows_com_apartment_scope.py:36 `hr`, dpdf_net_engine.py:49 `x`, speech_gate_parameter_config.py:177 `ms`) | opaque short names -> `folder`, `com_result`, `value_text`, `milliseconds` Fixed in f9839e9d; also short loop names in the new tests.
- [x] STYLE-11 | should | frontend/webapp/src/components/panels/PanelDenoise.vue:20 (DenoiseDeviceCard.vue:12, workstation/nodeCardStats.ts:57) | new code names the node state `s` (follows main's panel convention) -> `state`/`nodeState`, at least inside the new denoise files; rename `val` too Fixed in f9839e9d for `DenoiseDeviceCard`, `denoiseView` and `val`. `PanelDenoise` keeps the prop `s`: it is the contract every panel gets from the popup.
- [x] STYLE-12 | must | frontend/webapp/src/components/panels/denoiseDevices.ts:6 (also workstation/denoiseApi.ts, modelsApi.ts, profilesApi.ts, settingsNotice.ts, polling.ts, constants/denoiseConstants.ts) | many new functions have no docstring (AGENTS.md: every function) -> add one-line `/** */` Fixed in f9839e9d, including the files added since the research.
- [x] STYLE-13 | should | frontend/webapp/src/workstation/nodeCardStats.ts:63,66 (denoiseDevices.ts:7, ModelDownloadButton.vue:11) | nested ternaries -> guard-return helper or lookup Fixed in f9839e9d. The ternary in `PanelComp.vue` is main code.
- [x] STYLE-14 | must | tests/test_dsp_inference/test_gpu_adapter_probe.py:26 and test_windows_ml_catalog.py:90 | nested helpers `card` and `run` lack docstrings -> add Fixed in f9839e9d.
- [x] STYLE-15 | must | tests/integration/test_denoise_integration.py:16 | `SpeechGateTestConstants as K` in a file new on this branch, so STYLE-01/02 does not fully hold -> import and use the full name Fixed in f70079c3.
- [x] STYLE-16 | must | frontend/webapp/src/constants/denoiseConstants.ts:37 | `denoisePresetFor` has no docstring or comment (STYLE-12) -> add a one-line `/** */` Fixed in f70079c3.

## 2. RULES: code rules, documentation in step with code, test coverage

- [x] RULES-01 | must | tests/support/bypass_test_constants/bypass_test_constants.py:25 | DenoiseNode installs a BypassCrossfader but has no `NODE_CASES` row, and no test_m16 test checks its bypass clicks (CONTRIBUTING "bypass click-free" step 3) -> add the row(s), with a loaded fake engine so the delayed path is exercised, plus a stability-buffer case. (e8348b7e)
- [x] RULES-02 | must | src/dsp_nodes/denoise/__init__.py:1 | only node package without the offline CLI entry (`__main__`); AGENTS 3, CONTRIBUTING and ARCHITECTURE ("each __init__.py is directly runnable") require it -> add it as in the other nodes, making the runner wait for the model and worker (or mark `[?]` if offline denoise is not wanted). (76f25112)
- [x] RULES-03 | must | tests/integration | `denoise` is now wired in the full default chain (default_settings_factory.py:42) but no integration test covers it (CONTRIBUTING "Writing Tests") -> add one with the fake engine factory: speech_gate -> denoise in the pipeline, including gate-state injection and sleep. (e8348b7e)
- [x] RULES-04 | must | ARCHITECTURE.md:551 | source tree is wrong: denoise/ lists `denoise_sleep_controller` (does not exist), `dry_wet_mixer`, `late_hop_monitor` (both in dsp_math) and omits several classes; no `common/`, `win32/`, `dsp_inference/` entries; `app/` (l.564) and `api/` lack the new classes and counts are stale; `audio/` still lists com_guard_constants, wasapi_guid_struct, windows_com_apartment_scope (moved to win32); dsp_math comment lacks the new classes -> update the tree. (2d3c9759)
- [x] RULES-05 | must | POC_DEVELOPMENT_PLAN.md:748 | Task 16-003 says "DPDFNet on the GPU ... through ONNX Runtime DirectML"; DPDFNet runs on the processor only -> correct title and text, then regenerate deck_data (milestones.json repeats it). (2d3c9759, e3ec74e5)
- [x] RULES-06 | must | docs/dsp_research/README.md:46 | M16 row says "start of coding awaits approval" although M16 is built; ai_denoise.md:217 still says the POC plan names RNNoise/DeepFilterNet and a `denoise_fifo` -> update both. (2d3c9759)
- [x] RULES-07 | must | GUI_SPECIFICATION.md:395 | the table of REST routes used by the webapp lacks the new `/api/denoise/status`, `/api/models`, `/api/models/<id>`, `/api/models/<id>/download`, `/api/profiles`, `/api/profiles/apply` -> add rows. (2d3c9759)
- [x] RULES-08 | should | src/dsp_nodes/denoise/denoise_engine_loader/denoise_engine_loader.py:1 | nothing in dsp_nodes/denoise or dsp_inference calls DspLog, so a refused model, CPU fallback, engine crash/restart or dead Inworld child leaves no trace in `--dev` logs (AGENTS principle 5; only the supervisor logs some messages) -> `DspLog` on those control paths (never in m_process). (76f25112)
- [x] RULES-09 | should | src/app/game_activity_probe/game_activity_probe.py:1 | no test references this class (ctypes game detection that decides the warning; test_game_warning injects a fake probe) -> test its decision logic with the Windows calls stubbed. (e8348b7e)
- [x] RULES-10 | should | README.md:133 | defect register range says `KD-001 … KD-059`; the branch adds up to KD-066 -> update. (2d3c9759)
- [x] RULES-11 | should | docs/plans/m16_ai_denoise_plan.md:656,674 | the plan says it describes what is built, but `auto` GPU priority is on for Inworld and FastEnhancer-M (not DPDFNet-8) and the warning's smaller-model action saves FastEnhancer-S, or the processor without it (not DPDFNet-2) -> correct both lines, regenerate deck data Fixed in 78432a12 (also the warning's model list), deck in 665f0b68.
- [x] RULES-12 | should | docs/deck_data/plans/m16_t16003.json:596 (also m16_t16005.json:60,208; m21.json:302) | planned UML still names `m_is_game_running` and `Api_Keep_Omitted_Routing` (renamed by round 1 to `m_check_for_game`, `Api_Keep_Omitted_Global`) and the module `denoise_sleep_controller`, which does not exist (`dsp_math` `SilenceSleepController`) -> update the names and paths, regenerate the deck Fixed in 665f0b68 (and the m21 routing plan in 78432a12).

## 3. COMMIT: commit format (subject length does not matter this time)

Checked 127 commits (`main..1c2a213d`): all have a one-line `type(scope): imperative summary` subject, no body or trailers, a good SSH signature (`%G?` = `G`, verified against `allowed_signers`, one key), the same author and committer, and there are no merges or fixup/squash/WIP commits. The branch name fits the model; `main`, `dev` and `testing` are all at the merge base `03ec4c05`, so merging is a fast-forward with no conflicts. The last two commits (`46797ca9`, `1c2a213d`) are not pushed yet.

- [?] COMMIT-01 | should | commit `fc3b1315` | the generated-deck commit also changes code (`tools/docs_extractor/extractor_constants/extractor_constants.py`, adds `src.dsp_inference`) -> leave as is (recommended; splitting it means rewriting pushed history)
- [?] COMMIT-02 | should | commit `6f546c23` | a `docs(common)` md commit also changes `docs/deck_data/plans/m08.json` -> leave as is (recommended, same reason)

## 4. ENUM: enumeration split

- [x] ENUM-01 | should | src/dsp_inference/inference_constants/inference_constants.py:65 | `ID_DPDFNET8/2`, `ID_FASTENHANCER_S/M` retype `DenoiseEngineId` values (`ID_SILERO` is the fifth model id), and denoise_engine_factory.py:33 lists them again as `MODEL_IDS` -> add `ModelAssetId(StrEnum)` in dsp_inference/enums.py, use it for the catalog and `MODEL_IDS`, and take the four `DenoiseEngineId` values from it Fixed in e3e31fa2.
- [x] ENUM-02 | should | src/dsp_inference/inference_constants/inference_constants.py:22 | device keys `cpu/gpu/npu/apple` are a set of `KEY_*` constants, retyped in denoise_constants.py:16-17 (`DEVICE_AUTO`, `DEVICE_PATTERN`) -> `InferenceDeviceKey(StrEnum)` (AUTO, CPU, ANY_CARD="gpu", NPU, APPLE) in dsp_inference/enums.py and build the pattern from it (`KEY_CARD_PREFIX` stays a constant) Fixed in e3e31fa2.
- [x] ENUM-03 | should | src/dsp_nodes/denoise/denoise_parameter_config/denoise_parameter_config.py:22 | `USER_ENGINES` hand-lists every `DenoiseEngineId` member -> `tuple(item.value for item in DenoiseEngineId)`, as the other three `CHOICES` entries do Fixed in e3e31fa2.
- [x] ENUM-04 | should | src/app/game_warning_policy/game_warning_policy.py:13 | the "demanding models" set {inworld, fastenhancer_m} is defined twice (also `DenoiseParameterConfig.DEMANDING_ENGINES`); a change to one silently splits the warning from the priority -> one definition in the denoise package, used by both Fixed in e3e31fa2.
- [x] ENUM-05 | should | src/dsp_nodes/denoise/denoise_model_matrix/denoise_model_matrix.py:31 | the processor-only set {dpdfnet8, dpdfnet2} is written twice in this class (lines 16 and 31) -> one `PROCESSOR_MODELS` tuple used by `s_ModelsFor` and `s_IsProcessorModel` Fixed in e3e31fa2.
- [x] ENUM-06 | should | src/dsp_nodes/denoise/denoise_constants/denoise_constants.py:22 | `ENGINE_NAMES` is keyed by retyped engine strings -> key it by `DenoiseEngineId` members (StrEnum, so string lookups keep working) Fixed in e3e31fa2.
- [x] ENUM-07 | should | src/app/denoise_api_wiring/denoise_api_wiring.py:22 | literal `"fault"` health code -> `DenoiseHealth.FAULT.value`, as denoise_controller.py:119 does (and `NODE_ID = "denoise"` at line 13 -> `NodeIds.DENOISE`) Fixed in e3e31fa2.
- [x] ENUM-08 | should | frontend/webapp/src/workstation/denoiseApi.ts:23 | `kind`, `node.health`, `node.engine` are typed `string` but compared with literals in nodeCardStats.ts, denoiseCopy.ts, denoiseDevices.ts -> union types (`DeviceKind`, `DenoiseHealth`, `DenoiseEngineId`) mirroring the Python enums, so a mistyped code fails typecheck Fixed in e3e31fa2.
- [x] ENUM-09 | should | tests/test_config/test_denoise_gui_defaults.py:41 | the TS copies of the processor models (denoiseDevices.ts:4) and of the engine names (`denoiseEngineName`, denoiseConstants.ts:36) are repeated from Python but not compared -> assert both against `DenoiseModelMatrix` and `DenoiseConstants.ENGINE_NAMES` Fixed in e3e31fa2.
- [x] ENUM-10 | should | frontend/webapp/src/workstation/modelsApi.ts:7 | the download states are listed twice (type and `DOWNLOAD_STATES`) -> one `as const` array, derive `DownloadState` from it Fixed in e3e31fa2.
Round 2: No findings.

## 5. CLASS: functional class split (everything is a class; what is not a class is a utility)

- [x] CLASS-01 | must | src/dsp_nodes/denoise/denoise_node/denoise_node.py:44 | one 499-line class holds parameter accept/apply, engine lifecycle and preview cloning, delay geometry, sleep/rest, block processing and status reporting -> move status (with CLASS-02) into `DenoiseStatusReporter` and delay line, lag, geometry and worker push/pull into `DenoiseStreamAligner`, each in its own directory Fixed in 081e7c69.
- [x] CLASS-02 | must | src/dsp_nodes/denoise/denoise_node/utils.py:42 | `Denoise_Get_Health`, `Denoise_Publish_Status`, `Denoise_Build_Status` orchestrate worker, loader and telemetry: class logic in a utils file (only the two dB helpers are utilities) -> methods of `DenoiseStatusReporter` Fixed in 081e7c69.
- [x] CLASS-03 | must | src/dsp_nodes/denoise/denoise_engine_loader/denoise_engine_loader.py:28 | `Any`-typed factory, also in denoise_node.py:57 (DIP; scripted test factories have no contract) -> `IDenoiseEngineFactory` (m_plan, m_create, m_create_speed_check) in its own directory Fixed in e1435ccb.
- [x] CLASS-04 | must | src/dsp_nodes/denoise/denoise_engine_loader/denoise_engine_loader.py:52 | loader also owns the GPU priority (4 fields, apply/renew/query) and start-up qualification (`__m_start`, speed and output check) (SRP) -> `DenoisePriorityController` and `DenoiseEngineQualifier` Fixed in b8635ff4.
- [x] CLASS-05 | should | src/dsp_nodes/denoise/denoise_engine_factory/denoise_engine_factory.py:147 | factory both plans (device placement, fallback order, user messages) and builds engines, and hosts the Inworld runtime probe used by app wiring (line 59) -> `DenoiseEnginePlanner`; move `s_ProbeInworld` to its own runtime-probe class in dsp_inference Fixed in e1435ccb.
- [x] CLASS-06 | must | src/dsp_core/i_fixed_model_node/i_fixed_model_node.py:26 | the generic "fixed model" capability declares `m_get_denoise_status` (ISP: two concerns, one of them node specific) -> separate `IDenoiseStatusSource` (or `IStatusReportingNode`) used by `DenoiseApiWiring` Fixed in 081e7c69.
- [x] CLASS-07 | should | src/app/settings_api_wiring/settings_api_wiring.py:21 | a wiring class computes chain latency and repeats the `getattr(node, "m_get_latency_samples")` probe of `Pipeline_Node_Delay` (dsp_graph/audio_pipeline_service/utils.py:38) -> one `ILatencyReportingNode` contract in dsp_core, and a `ChainDelayReporter` class (or a pipeline method) instead of `s_DelayMs` Fixed in 081e7c69.
- [x] CLASS-08 | should | src/app/denoise_supervisor/denoise_supervisor.py:20 | one class does the poll thread, restart decision, game-warning composition and the two warning button actions that edit settings (line 207) -> `GameWarningActions` (disable, smaller model, enabled, engine beside games); supervisor keeps watching and restarting Fixed in 54d33be8.
- [x] CLASS-09 | should | src/app/game_warning_window/game_warning_window.py:209 | the window procedure's state (choice, deadline, hover) lives in three nested closures inside `__m_attach` -> `GameWarningMessageHandler` class with `m_` methods Fixed in 8afc424f.
- [x] CLASS-10 | should | src/dsp_nodes/denoise/inworld_engine/inworld_engine.py:89 | engine adapter also manages the child process (spawn, ready wait, log file and tail, kill, GPU process handle) -> `InworldChildProcess` class that the engine drives Fixed in 81de650a.
- [x] CLASS-11 | should | src/config/local_json_settings_repository/utils.py:103 | the new versioned-copy functions (free name, keep before upgrade, set newer aside, list copies) form one responsibility with a shared path argument -> `SettingsVersionArchive` class injected into the repository Fixed in e65fd298.
- [x] CLASS-12 | should | src/config/settings_schema_migrator/utils.py:223 | the new V4/V5 upgrades add two more lazy `from src.api import NodeIdNormalizer` imports (config depends upward on api to dodge a cycle) -> promote `NodeIdNormalizer` below both (src/common or dsp_core) and import it normally Fixed in 8e7af6d3.
- [x] CLASS-13 | should | tools/inworld_runtime/inworld_runtime_installer/inworld_runtime_installer.py:155 | the Windows installer's `s_Main` also picks and builds the Mac installer; the two share no interface -> `IRuntimeInstaller` and a small `InworldRuntimeCli` class that chooses one Fixed in 7ee8a800.
- [x] CLASS-14 | should | src/dsp_nodes/denoise/denoise_node/denoise_node.py:495 | the branch leaves several one-class files with no room under the 500-line limit: this node (495, after CLASS-01), settings_controller.py, application_launcher.py, pipeline_state_store_service.py and speech_gate_node.py (all 500; 487-499 on main), so the next change forces a rushed split or squeezed code -> move one cohesive responsibility out of each the branch grew (for the node, e.g. preview building and shadow setup into `DenoisePreviewCopies`) Fixed in f70079c3: new SettingsLayoutUpdater, LaunchStorageFactory, DebouncedFlushTimer, GateScratchBuffers and DenoiseRestController (preview copies already had their class); the five files are now 442, 484, 466, 488 and 476 lines.

## 6. REUSE: shared functions, new library candidates, FOSS model use

- [x] REUSE-01 | must | src/app/denoise_supervisor/denoise_supervisor.py:70 | own `threading.Thread` + stop event loop, though ARCHITECTURE section 10 says every new background loop uses `WorkerThread` -> give `WorkerThread` a daemon option (the supervisor must stay non-daemon) and use it with `m_wait_for_stop` Fixed in 20344177.
- [x] REUSE-02 | should | tools/model_fetcher/silero_model_fetcher/silero_model_fetcher.py:16 | second Silero download path: repeats the licence URL of `ModelAssetCatalog` and saves `LICENSE-silero-vad` where `PinnedModelFetcher` would save `LICENSE-silero`; the two also differ on a failed licence (Silero: no model; pinned: model installed without it) -> one licence-first path in `PinnedModelFetcher` from the catalog spec, keeping the present Silero file name Fixed in 20344177 (one licence name and catalog spec for both paths; a failed licence still behaves per path as before).
- [x] REUSE-03 | should | src/dsp_nodes/denoise/inworld_engine/inworld_engine.py:43, tools/inworld_runtime/inworld_runtime_installer/inworld_runtime_installer.py (`m_verify`) | the child program path `dsp_inference/inworld_child_main/__init__.py` is built twice with `parents[3]` -> one `InworldRuntimeLocator.s_ChildScript()` Fixed in 20344177.
- [x] REUSE-04 | should | tools/inworld_runtime/inworld_runtime_installer/inworld_runtime_installer.py (`s_Main`), src/dsp_inference/inference_device_catalog/inference_device_catalog.py:27 | the "Mac with an Apple chip" test is written twice -> one static `InferenceDeviceCatalog.s_IsApple()` Fixed in 20344177.
- [x] REUSE-05 | should | frontend/webapp/src/components/panels/SpeechGateModelCard.vue:19 | repeats the MB formatting of `denoiseCopy.ts:34` -> one shared size formatter used by both panels Fixed in 20344177 (dist in d1a4a905).
- [x] REUSE-06 | should | ARCHITECTURE.md:section 11 (`denoise/` tree) | still lists `dry_wet_mixer`, `late_hop_monitor` and `denoise_sleep_controller` in the node package; they are `dsp_math` library classes now (`silence_sleep_controller`) -> correct the tree (2d3c9759)
- [x] REUSE-07 | should | docs/dsp_research/ai_denoise.md:50 | licences are recorded for the models but not for the runtimes the installers add (PyTorch, triton-windows, MLX, Windows ML / Windows App Runtime) nor for the moonbox MLX port that is downloaded and run -> add one table: component, pinned version or revision, licence, redistributed (no) Fixed in 82533132 (versions that could not be checked read "not verified").
- [x] REUSE-08 | should | tools/inworld_runtime/inworld_runtime_installer/inworld_runtime_installer.py (`m_get_steps`) | `numpy`, `safetensors`, `soundfile`, `huggingface_hub`, `setuptools` are unpinned and the GitHub zip has no hash, so two installs can differ and the stamp does not notice; the CUDA path also saves no Inworld LICENSE/NOTICE, the MLX path does -> pin versions and keep the licence files (needs a tested version set) (fixed 7de2bd28: versions pinned, LICENSE and NOTICE saved; the commit-pinned source zip has no hash)

No new library proposed: the warning window, hotkeys and D3DKMT calls have one user each. Model downloads are pinned by revision or commit with SHA-256 checks; no model is bundled; no DSP formula outside `dsp_math` was found in the branch.

Round 2: No findings.

## 7. UI: frontend clarity

- [x] UI-01 | must | frontend/webapp/src/components/panels/denoiseCopy.ts:9 | Status says "Your microphone is passing through" for health dry even when "When the PC can't keep up" is Mute -> pass s.failPolicy and say the mic is muted. Fixed in ae6a7bdd.
- [x] UI-02 | must | frontend/webapp/src/components/panels/denoiseCopy.ts:8 | Every missing_model state says "Download a model to start", also when the device is gone or Inworld needs an NVIDIA card (node.message is hidden) -> show node.message, keep the download text as fallback. Fixed in ae6a7bdd.
- [x] UI-03 | must | frontend/webapp/src/components/panels/denoiseCopy.ts:39 | Any unusable Inworld reads "<reason>. To install it, run this command", also for no NVIDIA card or a slow card, even with an empty command -> add that sentence only when not installed and a command exists. Fixed in ae6a7bdd. Partly: the probe never reports "no card" or "slow"; only the sentence without a command was wrong.
- [x] UI-04 | must | frontend/webapp/src/components/panels/PanelDenoise.vue:23 | With model Automatic the priority tick box and its "why" use the first listed model, not the running one (a fallback gives the wrong default) -> use status.node.engine when set. Fixed in ae6a7bdd.
- [x] UI-05 | should | frontend/webapp/src/workstation/nodeCardStats.ts:63 | Canvas card shows raw states ("dry", "fault", "missing model") and badges "CHECK"/"PASS" that differ from the panel -> one plain-word map ("Paused: PC too slow", "Problem", "Model needed", "Off"). Fixed in ae6a7bdd.
- [x] UI-06 | should | frontend/webapp/src/components/panels/DenoiseLiveCard.vue:20 | Basic mode shows "Frame time", "Late %", "Added delay" jargon unexplained -> Advanced only, keep "Added delay" in Basic. Fixed in ae6a7bdd.
- [x] UI-07 | should | frontend/webapp/src/workstation/nodeCardStats.ts:71 | One setting is "Strength" in the panel but "Limit" on the card and "suppression limit" in preset summaries (overarchingPresets.ts:30) -> call it "Strength" everywhere. Fixed in ae6a7bdd.
- [x] UI-08 | should | src/dsp_nodes/denoise/denoise_constants/denoise_constants.py:83 | "The noise removal model keeps failing" does not say what happens to the voice or what to do -> add "Your microphone passes through/is muted. Restart the app or pick another model." Fixed in ae6a7bdd. Done in the panel, which knows the choice; the backend message is unchanged.
- [x] UI-09 | should | frontend/webapp/src/constants/clarifications.ts:281 | Help for model, device and "can't keep up" is shown under fixed "Higher/Lower" tags ("Higher: Mute") -> optional tag labels in ParamClarification, or name the choices without the tags. Fixed in ae6a7bdd. Optional tag names in ParamClarification.
- [x] UI-10 | should | frontend/webapp/src/workstation/denoiseApi.ts:89 | Server unreachable leaves "Checking your computer..." forever, or stale values as if live -> set denoiseStore.message on a failed poll and clear it on success. Fixed in ae6a7bdd.
- [x] UI-11 | should | frontend/webapp/src/components/panels/denoiseCopy.ts:54 | Hint promises a restart on save, but with can_restart False or a failed restart (denoise_supervisor.py:109-112, log only) nothing happens and the user is not told -> report the refusal in node status and show it. Fixed in ae6a7bdd.
- [x] UI-12 | should | frontend/webapp/src/workstation/profilesApi.ts:52 | "Start the Python backend to choose a profile." is developer wording -> "The app is not running. Start it to choose a profile." Fixed in ae6a7bdd.
- [x] UI-13 | should | frontend/webapp/src/components/ProfilePicker.vue:19 | New dialog has no role="dialog"/aria-modal/label, Escape does not close it (AppWorkstation.vue:81), focus is not moved in, cards ignore Space and have no aria-pressed -> add these. Fixed in ae6a7bdd.
- [x] UI-14 | should | frontend/webapp/src/components/panels/DenoiseDeviceCard.vue:37 | Selects and sliders have no accessible name, toggle buttons no aria-pressed, every download button reads only "Download" (also PanelDenoise.vue:53, DenoiseModelCard.vue:22) -> aria-label/aria-pressed. Fixed in ae6a7bdd.
- [x] UI-15 | should | frontend/webapp/src/components/panels/DenoiseLiveCard.vue:16 | 9.5-10px text in --text-dim (#546074) on the panel is about 2.7:1 contrast (also DenoiseModelCard.vue:27) -> use --text-muted and ra-form-hint size. Fixed in ae6a7bdd.
- [x] UI-16 | should | frontend/webapp/src/components/panels/PanelDenoise.vue:49 | New markup uses inline styles and a hard-coded #ffb74d instead of ra- BEM classes/tokens (PanelDenoise, Denoise*Card, ProfilePicker, GlobalSettingsModal) -> move into Stylus classes. Fixed in ae6a7bdd. The older inline dividers follow main's pattern and stay.
- [x] UI-17 | should | GUI_SPECIFICATION.md:214 | Spec puts the Inworld row under Advanced, the code shows it in Basic too (DenoiseModelCard.vue:27, needed for the install command) -> correct the spec. Fixed in ae6a7bdd.
- [x] UI-18 | must | src/app/denoise_supervisor/denoise_supervisor.py:130 | After a failed restart, going back to the running model clears the problem text; choosing the refused model again returns early without reporting, so the panel promises "The app restarts when you save this choice" and nothing happens -> report the stored reason again for a refused choice, or forget the refusal when no restart is pending; add a test Fixed in f70079c3, with a test that failed before.
- [x] UI-19 | must | frontend/webapp/src/components/panels/denoiseCopy.ts:21 | With the node bypassed (health off) the headline is the loader's message: "Noise removal starts as soon as audio runs through it" (audio runs, it is bypassed) or, after a fallback, "... is used instead" while nothing runs -> for health off say "Noise removal is off." Fixed in f70079c3: a bypassed node reports "Noise removal is off" (tested); a node that is on and still waiting keeps the loader's text. Bundle in b146cdd5.

## 8. QUALITY: branch style, bugs, threads, real-time safety, general code quality

- [x] QUALITY-01 | must | src/dsp_nodes/denoise/denoise_node/denoise_node.py:274 | preview copies are cached for the whole session (nothing calls the shadow pool's `m_clear`); an audio stop sets `__m_async` False and unloads them, and only graph nodes are started again (audio_pipeline_service.py:162), so after any engine restart (also a device change) the denoise preview never requests a model and plays the raw microphone, silently -> let a stopped copy restart itself (like the speech gate's `__m_lazy_async`), with a test: preview, stop, start, preview (`53064710`)
- [x] QUALITY-02 | must | src/dsp_nodes/denoise/denoise_engine_loader/denoise_engine_loader.py:204 | `m_request` creates and starts a thread inside `m_process` (`Thread.start` blocks until the new thread runs); a preview also builds a whole `DenoiseNode` (rings, mixer, resamplers) on the DSP thread before doing the same -> start the loader thread ahead of time and only set an event from the audio thread (`53064710`)
- [x] QUALITY-03 | must | src/app/app_restart_service/app_restart_service.py:72 | a saved model/device change starts a child and ends the parent: in a container started without a restart policy (`docker run`, compose `app-test-env`) Python is PID 1, so the container stops and takes the child with it; in a Linux/macOS terminal the child loses the foreground and Ctrl+C no longer stops it -> off Windows replace the process (`os.execv`, after stop) or do not restart and say so (`53064710`)
- [x] QUALITY-04 | should | src/app/app_restart_service/app_restart_service.py:50 | the app is stopped before the launch and the result of `stop` is ignored; if the launch then fails, `m_run_blocking` has returned and the process exits, although the class promises "a failed save or start keeps this process" (same if the port was not freed and the child fails to bind) -> start the app again on failure, or correct the promise and log that the app is closed (`53064710`)
- [x] QUALITY-05 | should | src/dsp_nodes/denoise/inworld_engine/inworld_engine.py:186 | `m_close` keeps `__m_child_pid`; when a restarted child hangs before reporting its own id, the timeout path runs `os.kill` on the old id, which Windows may have given to another program -> set it to 0 in `m_close` (test) (`53064710`)
- [x] QUALITY-06 | should | src/dsp_nodes/denoise/denoise_node/denoise_node.py:215 | `m_on_engine_loaded` reads `__m_async` before it sets `__m_ready`; `m_start_async_worker` running in between sees not-ready and the loader sees not-async, so no worker ever starts -> set `__m_ready` first, then check `__m_async` (starting twice is harmless) (`53064710`)
- [x] QUALITY-07 | should | .dockerignore:3 | `.venv-train` is excluded but the new `.venv-inworld` (several GB) is not, so it goes into the build context and, through `COPY . .`, into the test image -> add it (and `assets/models`) (`53064710`)

Checked without a finding: origin guard and body limit cover the new POST routes; model ids are validated and downloads are hash-pinned and atomic; installer commands are fixed lists without a shell; settings upgrade and downgrade keep a copy; audio-thread buffers are sized for the largest block; no debug files or new kinds of build artefacts were added.

Round 2: No findings. Checked: the QUALITY-01..07 fixes hold, loader/worker/preview start and stop across audio restarts, settings load and save, app restart, offline rendering; 214 targeted tests pass.

## 9. SIMPLE: simplification

- [x] SIMPLE-01 | should | src/dsp_inference/model_asset_spec/model_asset_spec.py:46,86,96,116 | properties `m_title`, `m_size_bytes`, `m_license_id`, `m_commercial_ok` are never read (only `m_to_dict`, which uses the private fields) -> delete the four properties Fixed in 0c099d10.
- [x] SIMPLE-02 | should | src/dsp_inference/gpu_adapter_info/gpu_adapter_info.py:31 | `GpuAdapterInfo.m_to_dict` has no caller in src, tests or tools -> delete Fixed in 0c099d10.
- [x] SIMPLE-03 | should | src/api/denoise_controller/denoise_controller.py:38,109 | `node_status` is always passed by the app, so the `not_built` placeholder is unreachable there; a missing node instead returns `{}` from `DenoiseApiWiring.s_GetNodeStatus` -> make `node_status` required and build the `not_built` answer in the wiring, the one place that knows the node is missing Fixed in 0c099d10.
- [x] SIMPLE-04 | should | src/dsp_nodes/denoise/denoise_hardware_advisor/denoise_hardware_advisor.py:12 | both runtime locators set `installed=True` only with `reason=""`, so `s_IsInworldUsable` and the API field `inworld.usable` (denoise_controller.py:131, denoiseApi.ts:36) repeat `installed` -> read `installed` and drop the method and the field Fixed in 0c099d10 (dist in 71413e26).
- [x] SIMPLE-05 | should | src/app/game_warning_policy/game_warning_policy.py:13 | `DEMANDING` repeats `DenoiseParameterConfig.DEMANDING_ENGINES` -> use the latter (one list for priority and warning) Fixed in e3e31fa2.
- [x] SIMPLE-06 | should | src/dsp_nodes/denoise/denoise_parameter_config/denoise_parameter_config.py:22 | `USER_ENGINES` lists every `DenoiseEngineId` member by hand, in enum order -> `tuple(item.value for item in DenoiseEngineId)`, as the other `CHOICES` do Fixed in e3e31fa2.
- [x] SIMPLE-07 | should | src/app/denoise_api_wiring/denoise_api_wiring.py:13 | literal `NODE_ID = "denoise"` repeats `NodeIds.DENOISE` -> use `NodeIds.DENOISE` Fixed in e3e31fa2.
- [x] SIMPLE-08 | should | frontend/webapp/src/workstation/denoiseApi.ts:78 | every 2 s poll makes one status request plus one `GET /api/models/<id>` per model, awaited in turn, to add `state`/`error` -> one `GET /api/models` (it returns all), or have the status answer carry both fields and drop `withDownloadState` Fixed in 0c099d10 (dist in 71413e26).
- [x] SIMPLE-09 | should | frontend/webapp/src/workstation/denoiseApi.ts:37,72 | `node.gpu_priority` is typed and parsed but never read (the panel derives the state itself) -> remove from the interface and parser Fixed in 0c099d10 (dist in 71413e26).
- [x] SIMPLE-10 | should | src/app/game_warning_window/game_warning_window.py:239,304 | leftover editing markers `# TRY return 0` and `# END` -> delete Fixed in 8afc424f.
- [x] SIMPLE-11 | should | tests/support/denoise_harness/denoise_harness.py:22 | `s_Class`/`MilestonePlanLoader.s_Require` "skip until it exists" indirection (also test_app_restart_service.py:35, test_game_warning.py:35, test_gpu_scheduling_priority.py:20, test_stft_window_option.py:29) is obsolete now that M16 is built: it returns `Any` and hides types -> import the classes directly Fixed in 0c099d10.
- [x] SIMPLE-12 | should | tests/support/fake_dpdf_net_session_host/fake_dpdf_net_session_host.py:44,71 | overrides `m_is_loaded` and `m_get_output_names` are never called by `DpdfNetEngine` -> delete Fixed in 0c099d10.
- [-] SIMPLE-13 | should | src/config/settings_schema_migrator/settings_schema_migrator.py:383,397 | `main` is at schema 4, so V4->V5 and V5->V6 both ship with this branch, and after V4->V5 the V5 denoise step does nothing -> merge into one V4->V5 step (`[?]` first: settings files written by this branch may already be at 5 or 6)

- [x] SIMPLE-14 | should | src/config/local_json_settings_repository/local_json_settings_repository.py:232 | builds its own factory-defaults `SettingsLoadOutcome`, a second copy of `__m_load_defaults` (split out by FUNC-07) -> give `__m_load_defaults` a `notice` argument and call it Fixed in f70079c3.
- [x] SIMPLE-15 | should | src/app/game_warning_window/game_warning_window.py:33 | `FIRST_BUTTON_ID` only aliases the handler's constant since the split -> use `GameWarningMessageHandler.FIRST_BUTTON_ID` here and in the window test, delete the alias Fixed in f70079c3.

## 10. FUNC: one purpose per function

- [x] FUNC-01 | must | src/dsp_nodes/denoise/denoise_node/denoise_node.py:478 | `m_get_denoise_status` also re-arms model loading (`m_retry_when_installed`, so the next audio block loads) and writes telemetry; neither is in name or docstring -> new `m_retry_load_after_download()` (add to `IFixedModelNode`) called by `DenoiseApiWiring.s_GetNodeStatus` before a read-only `m_get_denoise_status`; publish telemetry under an explicit `m_publish_denoise_status`, or state both calls in the caller Fixed in 07887718.
- [x] FUNC-02 | must | src/dsp_nodes/denoise/denoise_node/denoise_node.py:409 | `__m_is_resting` advances the sleep state and clears worker, delay line and mixer -> `__m_update_sleep(n) -> SleepState`; `m_process_core` calls `__m_restart_stream` on the change to ASLEEP Fixed in 07887718.
- [x] FUNC-03 | must | src/dsp_nodes/denoise/denoise_node/denoise_node.py:425 | `__m_play_without_engine` also starts the background model load -> `__m_request_engine()` called from `m_process_core`, then `__m_play_without_engine` only makes the output Fixed in 07887718.
- [x] FUNC-04 | must | src/api/settings_controller/utils.py:19 | `Api_Keep_Omitted_Routing` now also restores `usage_profile` -> rename `Api_Keep_Omitted_Global` and widen its docstring (or a second `Api_Keep_Omitted_Profile`) Fixed in 07887718.
- [x] FUNC-05 | must | frontend/webapp/src/workstation/settingsNotice.ts:8 | `isNew()` marks the notice as seen (writes localStorage) -> rename `claimNotice()` with a comment, or split `wasSeen()` / `markSeen()` Fixed in 07887718 (dist in a4e483b0).
- [x] FUNC-06 | should | src/config/local_json_settings_repository/utils.py:136 | `Config_Set_Newer_Aside` returns "" both for "not from a newer version" and "could not rename"; `m_save` then overwrites the newer file and `m_load` treats it as corrupt -> split `Config_Read_Newer_Version` (decide) from `Config_Set_Aside` (rename, error reported); save must stop when the rename fails (bug fix, needs a test) Fixed in 07887718.
- [x] FUNC-07 | should | src/config/local_json_settings_repository/local_json_settings_repository.py:101 | `m_load` (about 80 lines) does primary, newer-file fallback, quarantine, backup and defaults -> `__m_load_primary`, `__m_load_backup`, `__m_load_defaults`, like the new `__m_load_from_before` Fixed in 07887718.
- [x] FUNC-08 | should | src/app/denoise_supervisor/denoise_supervisor.py:100 | `m_tick` watches for games and restarts for a model change; its True means only the second -> `__m_watch_game()` and `__m_restart_for_new_choice() -> bool` Fixed in 07887718.
- [x] FUNC-09 | should | src/app/denoise_supervisor/denoise_supervisor.py:207 | `m_use_smaller_model` picks the fallback and saves it -> `__m_smaller_choice() -> dict` (decision) + save Fixed in 07887718.
- [x] FUNC-10 | should | src/app/game_warning_window/game_warning_window.py:209 | `__m_attach` (95 lines) declares user32 signatures and defines countdown, choice and message handling as closures, partly outside its `try` -> class `GameWarningMessageHandler` (`m_choose`, `m_refresh`, `m_handle`) + `__m_declare_signatures` Fixed in 8afc424f.
- [x] FUNC-11 | should | src/app/game_activity_probe/game_activity_probe.py:72 | `s_FindFullScreenProcess` mixes foreground lookup, exclusive-full-screen query and borderless heuristic with ignore lists -> `s_ForegroundWindow`, `s_IsExclusiveFullScreen`, `s_IsBorderlessGame(window, pid)` Fixed in 07887718.
- [x] FUNC-12 | should | src/app/game_activity_probe/game_activity_probe.py:27 | `m_is_game_running` also searches and remembers the game pid -> `__m_is_followed_game_alive()` + `__m_find_game()`, public call renamed `m_check_for_game` Fixed in 07887718.
- [x] FUNC-13 | should | src/config/usage_profile_service/usage_profile_service.py:75 | `m_build` writes node settings, graph wiring, layout and global keys in one body -> `c_WriteNodes`, `c_WriteGraph` (+ positions, audition), global keys stay in `m_build` Fixed in 07887718.
- [x] FUNC-14 | should | src/dsp_nodes/denoise/denoise_inference_worker/denoise_inference_worker.py:289 | `__m_run_hop` runs the model, resamples and writes output + marks, records statistics and restarts a dead engine -> `__m_infer_hop() -> good`, `__m_write_hop(good)`, `__m_account_hop(good, spent_ms)` (restart stays there) Fixed in 07887718.
- [x] FUNC-15 | should | src/dsp_math/stft_frame_processor/stft_frame_processor.py:35 | `m_configure(is_exact)` holds two normalisation methods behind a flag -> `__m_set_exact_synthesis(win_sq, hop)` and `__m_set_mean_cola(win_sq, hop)`; public signature unchanged Fixed in 07887718.
- [x] FUNC-16 | should | frontend/webapp/src/workstation/wsBridge.ts:282 | `noteServerInstance` reloads devices, routing and state on a restart, and `refreshDspHealth` now also applies game warning and that reload -> `hasRestarted(raw)` (note) + `reloadAfterRestart()`; `applyHealthPoll(data)` for the three effects Fixed in 07887718 (dist in a4e483b0).

Round 2: No findings.

## 11. CONFIG: values in configuration files, not hardcoded in logic

- [x] CONFIG-01 | should | src/app/game_warning_painter/game_warning_painter.py:12-47 | warning layout, ARGB palette, fonts and sizes are class attributes; BORDER_COLOR (game_warning_window.py:33) repeats a CSS token in BGR -> move to `src/app/game_warning_constants/` (a layout/theme part) and note or test the match with the `ws-1-shell-canvas-nodes.styl` tokens (3c660747)
- [x] CONFIG-02 | should | src/app/game_warning_window/game_warning_window.py:23-37 | timings, margin, Win32 ids of the warning (also message_handler.py:16-29, global_hotkey_listener.py:15) sit in the classes while GameWarningConstants exists -> move tunables (READY_TIMEOUT_S, TIMER_MS, MARGIN_PX, thread names) there (3c660747)
- [x] CONFIG-03 | should | src/app/denoise_supervisor/denoise_supervisor.py:27-30 | thread name, restart reason, message and app_restart_service.py:21-25 LAUNCH_ATTEMPTS/messages are class attributes -> an app constants module (e.g. `src/app/app_restart_constants/`) (3c660747)
- [x] CONFIG-04 | should | src/dsp_nodes/denoise/denoise_parameter_config/denoise_parameter_config.py:25 | DEMANDING_ENGINES is a tunable list buried in the class -> `denoise_constants.py` (c0ba3b9c)
- [x] CONFIG-05 | should | src/dsp_math/late_hop_monitor/late_hop_monitor.py:9 | defaults 200 / 75.0 repeat DenoiseConstants.LATE_WINDOW_HOPS / BUSY_PERCENTILE (the empty monitor at denoise_inference_worker.py:137 uses them); p99 is a literal here and in inworld_hop_handler.py:82 -> no defaults (pass C values) and one named LATE_PERCENTILE (c0ba3b9c)
- [x] CONFIG-06 | should | src/dsp_inference/inference_constants/inference_constants.py:97 | SAMPLE_RATE repeats DspBaseConstants.DEFAULT_SAMPLE_RATE; DenoiseConstants.HOP_MS and INWORLD_BLOCK_SAMPLES=960 restate HOP_SAMPLES -> derive them from one another (c0ba3b9c)
- [x] CONFIG-07 | should | src/dsp_inference/inference_constants/inference_constants.py:65 | commit hashes are written twice (SILERO_UPSTREAM_COMMIT and URL, INWORLD_COMMIT and INWORLD_PACKAGE_URL) -> build the URL from the constant, so an update changes one place (c0ba3b9c)
- [x] CONFIG-08 | should | tools/inworld_runtime/inworld_runtime_installer/inworld_runtime_installer.py:20 | "10 GB needed" repeats C.INWORLD_REQUIRED_FREE_BYTES -> format the message from the constant (c0ba3b9c)
- [x] CONFIG-09 | should | src/dsp_nodes/denoise/denoise_output_check/denoise_output_check.py:22-27,60 | test-signal pitch 120/40/1.5 Hz, syllable 4 Hz and 1e-30 floor are literals in logic beside OUTPUT_CHECK_* -> `denoise_constants.py` (c0ba3b9c)
- [x] CONFIG-10 | should | src/config/usage_profile_service/usage_profile_service.py:32-44 | canvas places of profile chains repeat the grid of DefaultSettingsFactory.DEFAULT_NODE_POSITIONS and are class attributes -> one layout constants module used by both (3c660747)
- [x] CONFIG-11 | should | frontend/webapp/src/constants/nodePresets.ts:24-28 | limits 12/28/42/60 repeat DENOISE_PRESETS in denoiseConstants.ts (the parity test does not cover this copy) -> take the values from DENOISE_PRESETS (eed8aff8)
- [x] CONFIG-12 | should | frontend/webapp/src/components/panels/PanelDenoise.vue:20,28 | fallbacks `28` and `'dpdfnet8'` are untested copies of the backend defaults -> constants in `constants/denoiseConstants.ts` (eed8aff8)
- [x] CONFIG-13 | should | frontend/webapp/src/workstation/profilesApi.ts:82-92 | toast durations 4200/5200 inline, repeated in wsSettingsTransfer.ts, GlobalSettingsModal.vue:93; TOAST_MS defined three times with other values (wsMonitorOutput, wsOutputRouting, settingsNotice) -> one toast-duration constants file in `constants/` (eed8aff8)
- [x] CONFIG-14 | should | frontend/webapp/src/workstation/denoiseApi.ts:8 | poll intervals are spread over denoiseApi, profilesApi (DELAY_POLL_MS), OutputDestinationPicker.vue:8, speechGateModelApi, wsBridge -> `constants/pollingConstants.ts` (eed8aff8)
- [x] CONFIG-15 | should | frontend/webapp/src/workstation/micOptions.ts:30 | LOW_QUALITY_MAX_HZ threshold and the hint text live in logic -> `constants/` (eed8aff8)
- [?] CONFIG-16 | should | src/app/game_warning_constants/game_warning_constants.py:15-48 | hotkeys, ignored programs/window classes, ignored Steam app ids, auto-dismiss time (and InferenceConstants.WORK_CARD_NAMES, SEPARATE_CARD_MB) need a code change to adjust; only `game_warning` on/off is a setting -> proposal: a committed `assets/config/app_tuning.json` with an optional per-user override beside the settings file, read once at start through a typed loader in src/config, constants staying as fallback (user, 2026-12-24: deferred, not part of this merge)
- [x] CONFIG-17 | should | src/dsp_inference/inworld_child_process/inworld_child_process.py:24-25 | the class added in round 1 keeps the tunables STOP_TIMEOUT_S and LOG_TAIL_BYTES as class attributes -> move them to `InferenceConstants` beside the other INWORLD_ values Fixed in f70079c3.
