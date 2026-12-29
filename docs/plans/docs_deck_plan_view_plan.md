# Docs Deck: Milestone "Plan" View (planned UML, interfaces, steps, TDD tests)

> **Status (2026-12-09): approved 2026-12-07 (memory `20261207-013`) and SHIPPED (commit 84beb85); extended 2026-12-09 with several plans per milestone (task chips).** Originally: Plan review. Requested 2026-12-07 (memory `20261207-012`): the M10 plan documentation page lives in the Vue docs deck, reusable for every future milestone.
> **Scope**: `frontend/docs-deck/` (Vue 3 + Vite + TS + Stylus; no new libraries), `tools/docs_extractor/` (validator), `docs/deck_data/plans/` (hand-authored plan data), `tests/architecture/`.

---

> Sections 0 to 5 are the plan of 2026-12-07: they describe the state before the view was built. Names in them that changed since are corrected.

## 0. Problem

- The deck's UML page (`#/uml`) is generated from existing code, so planned classes are invisible until they are implemented.
- The milestone page (`#/milestone`) shows task checkboxes only.
- AGENTS.md (Plan → Plan review gate) requires the plan's classes, enums, method signatures, constants and algorithm to be in `docs/deck_data/` before `Implement`. No such format existed at that time.

## 1. Solution Overview

1. **Plan data format**: one hand-authored JSON file per planned task, `docs/deck_data/plans/<milestone_id>.json` (a milestone can have several, e.g. `m10_t10002.json`), plus `docs/deck_data/plans/index.json`, which lists the milestones that have plan data. The Vite `copy-deck-data` plugin already copies all of `docs/deck_data/` into `docs/plans/deck_data/`.
2. **Deck UI**: the milestone page (`#/milestone?m=m10`) gets a two-tab switch, **Progress** (today's view) and **Plan** (new), encoded as `&tab=plan` in the existing `NavState` hash. No 7th page, so the AGENTS.md 6-page set is unchanged. The Plan tab has these sections:
   - Header: status, version, source markdown path, research links.
   - **Planned UML class diagram** (SVG, layered by library layer).
     - Every box shows a new / edit / enum badge.
     - A box also shows ✓ "in code" when a class of the same name exists in `uml.bundle.json`; clicking it jumps to `#/uml?cls=<id>`.
   - **Class and interface cards**: stereotype, module path, docstring, constants/attributes, method signatures.
   - **Sequence diagrams** (SVG lifelines), e.g. per-block processing and the slope change.
   - **Implementation steps**: ordered and layer-tagged, listing the files touched, the tests each step must turn green, and the gate command.
   - **TDD test matrix**: test id, file, verified behaviour, threshold. Status is `written` or `pending`.
   - **Decisions**: the plan-review resolutions.
3. **Validation**: a new `PlanDataValidator` (Python, `tools/docs_extractor/`) checks schema and referential integrity:
   - relations and sequences reference declared classes;
   - every step's tests exist in `tests[]`;
   - a `written` test's file exists on disk;
   - a step's `files` paths are well-formed.

   It runs in `py tools/docs_extractor/__init__.py --verify` and in a new architecture test, so broken plan data fails CI like UML drift does.

## 2. Plan Data Schema (`docs/deck_data/plans/<milestone_id>.json`)

```jsonc
{
  "schema": 1,
  "milestone_id": "m10", "task_id": "10-001", "version": "2.1",
  "status": "plan_review",                       // plan | plan_review | approved | implementing | done
  "title": "…", "summary": "…",
  "source_md": "docs/plans/m10_high_pass_filter_plan.md",
  "research": [{ "id": "HPF-2", "label": "Audio EQ Cookbook (W3C 2021)", "url": "https://…" }],
  "classes": [{
    "name": "HpfCascadeEngine", "stereotype": "class",   // class | enum | interface | constants
    "change": "new",                                      // new | edit | existing
    "layer": "dsp_nodes", "module": "src/dsp_nodes/highpass/hpf_cascade_engine",
    "doc": "…", "attributes": ["…"],
    "methods": [{ "name": "m_process_into", "signature": "(src, dst, count: int) -> int", "doc": "…" }]
  }],
  "relations": [{ "src": "HpfSlopeTransition", "dst": "HpfCascadeEngine", "kind": "composes", "label": "2" }],
                                                          // inherits | implements | composes | uses
  "sequences": [{ "id": "process", "title": "…", "participants": ["…"],
                  "messages": [{ "from": "…", "to": "…", "text": "…", "note": "…" }] }],
  "steps": [{ "id": "S1", "title": "…", "layer": "dsp_math", "files": ["…"], "tests": ["T-SMO-01"], "gate": "…" }],
  "tests": [{ "id": "T-SMO-01", "file": "tests/…py", "name": "test_…", "verifies": "…",
              "threshold": "…", "status": "written" }],
  "decisions": [{ "id": "O1", "text": "…" }]
}
```

`index.json`: `{ "schema": 1, "plans": [{ "milestone_id": "m10", "file": "plans/m10.json" }] }`.

## 3. File Inventory

| Path | Content | Kind |
| :--- | :--- | :-: |
| `frontend/docs-deck/src/types/plan.ts` | `PlanDoc`, `PlanClass`, `PlanMethod`, `PlanRelation`, `PlanSequence`, `PlanStep`, `PlanTest`, `PlanIndex` | new |
| `frontend/docs-deck/src/types/deck.ts` | `NavState.tab?: 'progress' \| 'plan'` | edit |
| `frontend/docs-deck/src/composables/useDeckRouter.ts` | parse/encode `tab` | edit |
| `frontend/docs-deck/src/api/planLoader.ts` | `loadPlanIndex()`, `loadPlanDocsLazy(milestoneId)` (all plan files of the milestone, cached, axios via `sharedHttpClient`) | new |
| `frontend/docs-deck/src/components/RaPlanClassDiagram.vue` | Layered SVG UML: column per layer (`dsp_core` → `dsp_math` → `dsp_nodes` → `config` → `api` → `webapp` → `tests`), boxes with name, stereotype, change badge and method count, orthogonal edges with UML markers (triangle = inherits/implements, diamond = composes, open arrow = uses), click to select | new |
| `frontend/docs-deck/src/components/planDiagramLayout.ts` | Pure layout geometry of the class diagram (§4) | new |
| `frontend/docs-deck/src/components/RaPlanView.vue` | Plan tab body: loads the milestone's plan files and renders the Plan components | new |
| `frontend/docs-deck/src/components/RaPlanClassCard.vue` | Selected class detail: module, doc, attributes, method signature table, "in code" link | new |
| `frontend/docs-deck/src/components/RaPlanSequenceSvg.vue` | Lifelines + ordered message arrows + notes | new |
| `frontend/docs-deck/src/components/RaPlanStepList.vue` | Ordered steps with layer pill, files, linked test ids, gate command | new |
| `frontend/docs-deck/src/components/RaPlanTestMatrix.vue` | Table of tests (id, file, verifies, threshold, status pill); filter by step | new |
| `frontend/docs-deck/src/pages/RaPageMilestoneDetail.vue` | Progress / Plan tab switch; renders `RaPlanView`, which shows "No plan data" when there is none | edit |
| `frontend/docs-deck/src/styles/plan.styl` | `.ra-plan-*` BEM styles using shared tokens | new |
| `tools/docs_extractor/plan_data_validator/` | `PlanDataValidator(repo_root).m_validate_all() -> ServiceResult[list[str]]` (error list) | new |
| `tools/docs_extractor/docs_extractor_cli/…` | Call the validator in `--verify` | edit |
| `tests/architecture/test_plan_data.py` | Validator passes on the repo; negative cases (dangling relation, missing test file) fail | new |
| `docs/deck_data/plans/index.json`, `docs/deck_data/plans/m10.json` | First plan data (M10 v2.1) | new |
| `AGENTS.md` (§ Planning gate) | One line: plan data lives in `docs/deck_data/plans/<milestone>.json` (schema 1) | edit (needs your OK) |

All new `.vue` / `.ts` files are kept under 250 lines (hard limit 500). No libraries are added beyond `vue`, `lodash-es` and `axios`.

## 4. Layout Algorithm (`RaPlanClassDiagram`)

- Columns: fixed layer order; classes absent from a layer collapse that column.
- Rows: classes sorted by change (`new`, `edit`, `existing`) then name. Box height = header + min(methods, 4) lines + "+n more".
- Edges: elbow paths from the right side of the source to the left side of the target. Same-column edges route around the right side. Kind decides the marker.
- `viewBox` scales to content, and the SVG scrolls horizontally inside the card. The pure geometry lives in `planDiagramLayout.ts` so it can be unit-checked by `typecheck`.

## 5. Implementation Steps

1. Schema types + loader + router `tab` (`typecheck`).
2. `PlanDataValidator` + `test_plan_data.py` + `--verify` hook (`pytest tests/architecture/ -q`).
3. `m10.json` + `index.json`; the validator passes.
4. Components and the tab in `RaPageMilestoneDetail` (`check:standards`, `typecheck`, `build`).
5. Manual check: open `docs/plans/index.html#/milestone?m=m10&tab=plan` via the HTTP server and verify the diagram, cards, sequences, steps and tests.
6. Docs sync: AGENTS.md line, `ARCHITECTURE.md` docs-deck note, `CHANGELOG.md`.

## 6. Risks

- **Hand-authored JSON drifts from the plan markdown.** Mitigation: the JSON becomes the primary plan artefact for classes, steps and tests. The markdown keeps the narrative and research and links to the deck view.
- **After implementation, planned and real signatures may differ.** The "in code" badge shows presence only, not a signature diff. A signature diff is a possible later extension.
