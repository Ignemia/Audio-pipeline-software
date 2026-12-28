# Ultra review report: new GUI and Simply Voice rename (M-GUI)

Report date: 2026-12-27. Branch: `feature/IMPLEMENT-new_gui` (pre-squash; renamed and squashed to `feature/M-GUI-simply_voice` on 2026-12-28 — commit hashes in this report refer to the pre-squash branch).

## 1. Bottom line

The cloud review returned **5 findings. One is a real defect on the branch, and it is minor.** The
other four were correct about the tree the reviewer was given, but that tree held only part of the
change. They do not apply to the branch.

| ID | Reviewer's severity | Subject | Verdict on the branch |
|----|---------------------|---------|-----------------------|
| UR-1 | normal | Missing `workstation.styl`, webapp cannot build | Does not apply |
| UR-2 | normal | Tests still use old names and schema 8 | Does not apply |
| UR-3 | normal | Docs deck data not regenerated | Does not apply |
| UR-4 | nit | Tracked `dist` not rebuilt | Does not apply |
| UR-5 | nit | Old settings come back after they are deleted | **Real, reproduced, fixed in `d534f4b8`** |

**Action needed:** none for UR-5, fixed on 2026-12-28 (section 5). Do not read this run as a review of
the whole change (section 3).

## 2. What was reviewed

| Item | Value |
|------|-------|
| Tool | Claude Code `/ultrareview` (cloud multi-agent review), task `r59uur7g2` |
| Reviewed tree | Local branch `review/ultra-code`: base `dev` plus staged, uncommitted files |
| Base | `dev` at `fc99e23b` |
| Size reviewed | 206 files, +4450 / -2212 lines |
| Commit used to check the findings | `2f7ad1cd` on `feature/IMPLEMENT-new_gui` |
| Size of the whole change against `dev` | 118 commits, 1346 files, +13299 / -6018 lines |

`2f7ad1cd` is local only: the branch is 89 commits ahead of `origin`. Anyone checking this report
from the remote sees older code until the branch is pushed.

## 3. Coverage and limits

The change was split into two review runs. This report covers **only the first, the code half**.

Not part of this run:

- **Styles and tests.** They are on `review/ultra-styles` (commit `2c4047f9`, 76 files). No result
  for that second run is recorded here.
- **Generated files:** the built webapp (`frontend/webapp/dist`) and the docs deck data.
- **Documentation.** The run was set up for code files. `docs/plans` and `docs/deck_data` alone are
  1010 of the 1346 changed files.

The exact list of the 206 files was not saved.

**The split caused the false positives.** All three findings rated `normal` came from files that
were left out. For a further run, include the files the code depends on (styles, tests, generated
data) or tell the reviewer that they are held elsewhere.

## 4. Findings that do not apply

### UR-1: missing `workstation.styl`

- **Claim:** `frontend/webapp/src/main.ts:4` imports a stylesheet that does not exist, so build and
  dev runs fail, pages are unstyled and the bundled fonts are unused.
- **Checked:** the file exists and imports the token, `ws-*` and `sv-*` sheets.
  `sv-0-tokens.styl` references the bundled fonts. `review-page.styl`, which the reviewer saw as
  orphaned, is no longer on the branch.
- **Proof:** `vue-tsc --noEmit` passed and `vite build` succeeded (224 modules).

### UR-2: tests still use the old names

- **Claim:** tests still import `ResonantHttpRequestHandler` and expect "ResonantAudio" and
  settings schema 8 (`test_server.py`, `test_packages.py`, `test_eq_settings.py`,
  `transfer_api_constants.py`).
- **Checked:** all four use the new names and schema 9. So does `export_probe_constants.py`, a
  fifth place with the old file name that the review did not list.
- **Proof:** 56 of 56 tests passed in the flagged files, the other tests that use these constants
  and the folder migration tests.

### UR-3: docs deck data not regenerated

- **Claim:** the deck pages read `ms.label`, but the committed `milestones.json` files only have
  `number`.
- **Checked:** both `milestones.json` files carry `label`.
- **Proof:** `docs_extractor --verify` reports the bundles and plan data as synchronized.

### UR-4: tracked `dist` not rebuilt

- **Claim:** the served bundle still matches "newer ResonantAudio schema version", so a settings
  file from a newer schema shows the wrong message.
- **Checked:** source and bundle both match `/newer .*schema version/`, whatever the app is called.
- **Proof:** a fresh build into a separate folder is identical to the tracked `dist`, file for file.

## 5. UR-5: old settings come back after they are deleted (fixed)

**Fix (`d534f4b8`, 2026-12-28):** the suggested marker, `copied-from-former-name`, with tests for a
deletion after a copy, for a folder that had settings before the marker existed, for deleting the whole
new folder (which copies again, as documented) and for a marker that cannot be written. The text below
describes the defect as it was.

**Where:** `src/app/launch_storage_factory/launch_storage_factory.py:58-76` calls
`SettingsFolderMigrator.s_Migrate` on every start
(`src/config/settings_folder_migrator/settings_folder_migrator.py`).

**Cause:** the only "already migrated" test is whether the new folder holds `settings.json` or
`settings.json.bak`. Nothing records that a copy has happened, and the old folder is only read.

**Trigger:** all of these together:

1. The old `ResonantAudio` settings folder still exists.
2. The `SimplyVoice` folder has neither `settings.json` nor `settings.json.bak`, because the user
   deleted them to reset the app or lost them.
3. Neither `--config-dir` nor the settings folder environment variable is set.
4. `--no-persist` is not used.

**Effect:** the next start copies the settings from before the rename, including older kept
versions and quarantined `.corrupt.*` files, instead of starting from defaults. The old folder is
not changed, but a file in the new folder with the same name as an old one is overwritten.

**Reproduction** (temporary folders, calling the migrator directly):

```text
first start, copied: True
normal start, copied: False
user deletes the settings to reset the app
next start, copied: True
settings now: {"from": "before the rename"}
```

**Suggested fix** (not implemented):

- Write a marker file into the new folder after a successful copy, and also when the folder already
  has settings, so that installs which already ran the copy are covered.
- Skip the migration when the marker is there.
- Never write the marker after a failed copy, so the retry on the next start keeps working.
- Leave the old folder untouched, so an older version of the app still works with it.
- Put the marker's file name in a constants class.

Renaming the old folder would also stop the repeat, but it breaks the older version.

**Tests:** none covers deletion after a migration. Add one. Four assertions in
`tests/test_config/test_settings_folder_migration.py` compare the exact content of the new folder
and will need the marker added (lines 53, 67, 104 and 133). After the code change, regenerate the
docs deck.

**Limit of the suggested fix:** someone who deletes their settings before the first start of the
fixed version still gets the old ones back once.

## 6. Verification done for this report

Run on `2f7ad1cd`, on Windows, without real audio devices or the graphics card.

| Check | Result |
|-------|--------|
| `pytest` on 7 files (section 4, UR-2) | 56 passed |
| `npm run typecheck` (webapp) | passed |
| `vite build` into a separate folder | passed, output identical to tracked `dist` |
| `tools/docs_extractor --verify` | synchronized |
| UR-5 reproduction script | defect confirmed |

**Not run:** the full test suite, `ruff`, `pyrefly`, the architecture tests, the frontend standards
check and frontend unit tests, the docs-deck build, and the running app. This report is not a merge
gate.

## Appendix: the reviewer's original text

Lightly formatted, wording unchanged. "Base" means `dev`.

### UR-1 (normal), `frontend/webapp/src/main.ts:4`

> main.ts now imports './styles/workstation.styl', but that file does not exist. Only the old
> ws-1..ws-9 files and review-page.styl are in src/styles, and nothing imports review-page.styl or
> the new woff2 fonts any more.

Reasoning:

> `vite build` (and `vite dev`) for the webapp fails with "Failed to resolve import
> ./styles/workstation.styl", so the frontend cannot be built after this change. The base build
> works. The entry used to import the nine ws-*.styl sheets, and reviewMain imported
> review-page.styl. Now no stylesheet is reachable: even if the import were removed, the
> workstation, the Compare tab (ReviewSidebar/ReviewWorkspace, which used review-page.styl via the
> deleted reviewMain path) and the bundled Inter/Roboto Mono fonts (no `@font-face` references them
> anywhere) would render unstyled. vue-tsc does not check side-effect imports, so only the bundler
> catches this. Fix: add workstation.styl to the change, importing the ws-* sheets,
> review-page.styl and the `@font-face` rules.
>
> Verification: normal. This breaks every build and dev run of the webapp.
> `frontend/webapp/src/main.ts:4` now has `import './styles/workstation.styl';`, which replaces the
> nine `ws-*.styl` imports. That file does not exist. A Glob of `frontend/webapp/**/*.{styl,css}`
> finds only `review-page.styl`, `ws-1-shell-canvas-nodes.styl` through `ws-9-eq-presets.styl`, and
> the stale `dist/` CSS. The path is relative, so no alias can resolve it, and Vite stops with an
> unresolved-import error. On the base, `main.ts` imported nine sheets that do exist, so the build
> worked there.
>
> The rest of the claim also holds.

### UR-2 (normal), `src/api/__init__.py:40-41`

> The rename was not carried into the test suite. `src.api` no longer exports
> `ResonantHttpRequestHandler`, but tests/test_api/test_server.py:13 still imports it, so that whole
> test module fails at import. Fix: update every test that checks the old names or schema 8 in one
> pass, which covers the 4 sites listed. Same pattern at 4 sites (tests/test_api/test_server.py:13,
> tests/test_packages.py:22, tests/test_config/test_eq_settings.py:72,
> tests/support/transfer_api_constants/transfer_api_constants.py:23).

Reasoning:

> After this change, running pytest gives an ImportError while collecting
> tests/test_api/test_server.py: `from src.api import ... ResonantHttpRequestHandler` no longer
> resolves. None of the HTTP server tests in that file run (keep-alive timeout, handle_one_request
> disconnect handling), and on the base branch they all ran. Three more tests now fail on a stale
> expectation. tests/test_packages.py:22 asserts the app name is "ResonantAudio", but
> AppMetadata.NAME is now "Simply Voice". tests/test_config/test_eq_settings.py:72 asserts
> CURRENT_SCHEMA_VERSION == 8, but it is now 9. The transfer API test constant FILENAME_PREFIX
> "resonantaudio-settings-v8-" no longer matches the exported name "simplyvoice-settings-v9-...".
> The suite (and the docker-compose test/sca profiles that run it) goes red, and a regression in the
> renamed handler would go unnoticed.
>
> Verification: normal: this breaks as soon as the test suite runs on the merged tree.
> src/api/__init__.py now imports and exports only `SimplyVoiceHttpRequestHandler`
> (`from src.api.simply_voice_http_request_handler import SimplyVoiceHttpRequestHandler`). The old
> package src/api/resonant_http_request_handler is gone: `ls` reports it does not exist. No test
> files are modified in the diff (`git status --short tests` is empty).

### UR-3 (normal), `frontend/docs-deck/src/pages/PageMilestones.vue:46`

> The docs deck now renders `ms.label`, and PlanMarkdownParser now emits `label` instead of
> `number`. The committed deck data (docs/deck_data/milestones.json,
> docs/plans/deck_data/milestones.json) was not regenerated and still has only `number`, so every
> milestone label renders as empty or undefined.

Reasoning:

> The deck loads ./deck_data/milestones.json as committed (deckLoader.ts:66). Each milestone card,
> the selector in PageMilestoneDetail and PagePhaseDetail, and the
> 'Milestone {{ milestone.label }}' heading lose their M01..M21 identifiers. Before this change they
> showed 'M01' and similar from `number`. Fix: regenerate and commit deck_data with the new
> extractor, or fall back to `number` when `label` is missing.
>
> Verification: normal. Trigger: anyone opens the docs deck with the committed data, which is the
> default because the deck loads it as-is. The diff changes PageMilestones.vue:46 to
> `{{ ms.label }} · {{ ms.phase_id }}`. It makes the same change in PageMilestoneDetail.vue (the
> `<option>` text and the `Milestone {{ milestone.label }}` heading) and in PagePhaseDetail.vue
> (`Milestone {{ ms.label }}`). deck.ts swaps `number: number` for `label: string`, and
> PlanMarkdownParser now emits `"label": label` instead of `"number": m_num`.
>
> The committed data was not regenerated.

### UR-4 (nit), `frontend/webapp/src/workstation/wsSettingsTransfer.ts:10`

> The webapp bundle in the tracked frontend/webapp/dist, which the server serves
> (HttpServerConstants.MOCKUP_REL_DIR) and the Dockerfile copies, was not rebuilt. Its import
> handler still matches the literal 'newer ResonantAudio schema version', but the server now sends
> 'newer Simply Voice schema version'.

Reasoning:

> After this change the Python server and the Docker image serve the old
> dist/assets/main-DdNDVMcf.js, and the missing workstation.styl blocks a rebuild. That bundle
> checks `reason.indexOf('newer ResonantAudio schema version')`.
> SettingsSchemaConstants/SettingsImportConstants now build the message from AppMetadata.NAME
> ('Simply Voice'), so when a user imports a settings file from a newer schema, the toast says
> 'import failed: <reason>' instead of the dedicated 'refused' message. On base the strings matched.
> The stale bundle also still assumes SETTINGS_SCHEMA_FALLBACK_VERSION 8, the old card grid and the
> ResonantAudio titles, even though the backend now migrates layouts to schema 9. Fix: rebuild and
> commit dist together with the source change (or stop tracking dist and build it in the Docker
> image).
>
> Verification: nit. Trigger: a user imports a settings file written by a newer schema while the
> server or Docker image serves the tracked, stale `frontend/webapp/dist`.
>
> What I checked:
> - The dist is tracked and served. `.gitignore:79-80` (`!frontend/webapp/dist/**`) keeps it in git.
>   `HttpServerConstants.MOCKUP_REL_DIR = "frontend/webapp/dist"` serves it, and `Dockerfile:68`
>   copies it (`COPY frontend/webapp/dist ./frontend/webapp/dist`).
> - The change does not touch it. `git diff fc99e23b... --stat -- frontend/webapp/dist` is empty.

### UR-5 (nit), `src/app/launch_storage_factory/launch_storage_factory.py:61-69`

> The folder migration has no one-time marker. It runs on every start where the new SimplyVoice
> folder has neither settings.json nor settings.json.bak. That means that long after the upgrade, a
> missing settings file brings back the old ResonantAudio settings instead of starting from
> defaults.

Reasoning:

> Trigger: a user who upgraded months ago deletes settings.json and settings.json.bak in the
> SimplyVoice folder to reset the app, or loses both files.
> `SettingsFolderMigrator.s_HasSettings(new_dir)` is then False and the old ResonantAudio folder is
> still there, because the migrator only reads it and never marks it. On the next start `s_Migrate`
> copies the stale pre-rename settings, plus any `.corrupt.*` or other leftover files, into the new
> folder. The user gets an old configuration back instead of a reset. On the base branch, an empty
> config folder always meant defaults. A correct fix makes the migration happen once, for example by
> writing a marker in the new folder or renaming or marking the old folder after a successful copy,
> so later starts never copy from the old folder again.
>
> Verification: nit. Trigger: any later start where the SimplyVoice folder has neither settings.json
> nor settings.json.bak while the old ResonantAudio folder still exists (and
> SIMPLY_VOICE_CONFIG_DIR/--config-dir are not set). The mechanism is as described.
> `__m_prepare_config_dir` (launch_storage_factory.py:62-69) calls
> `SettingsFolderMigrator.s_Migrate(former, current)` on every start, and nothing records that a
> migration already happened.
