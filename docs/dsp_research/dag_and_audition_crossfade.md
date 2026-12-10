# DSP Research Dossier: Topological DAG, Audition Crossfade & A/B Comparison — Milestone 08

> **Target classes**: `AudioGraphService` / `CompiledExecutionPlan` (`src/dsp_graph/`), `AuditionConstants` (`CROSSFADE_MS = 5.0`), `ParametricCrossfader` (`src/dsp_math/`), `DualTrackRecorderService` (`src/audio/`), review page `frontend/webapp/src/review`.
> **Status**: Baseline complete (rev. 1, 2026-12-09). Working dossier: `agent_memory/artifacts/dossiers/m08_dag_audition/` (local, untracked).

## 1. Verified Bibliography
| # | Source | URL / DOI | Used for |
| :- | :--- | :--- | :--- |
| **[DA-1]** | A. B. Kahn, "Topological sorting of large networks", CACM 5(11), 1962 | https://doi.org/10.1145/368996.369025 | execution ordering (paywalled; DOI not re-verified) |
| **[DA-2]** | W3C Web Audio API 1.1, "Rendering an Audio Graph" | https://www.w3.org/TR/webaudio/ | graph rendering model |
| **[DA-3]** | ITU-R BS.1116, BS.1534 (MUSHRA) | https://www.itu.int/rec/R-REC-BS.1116 , https://www.itu.int/rec/R-REC-BS.1534 | level-matched, blind A/B methodology (abstract pages only) |

## 2. As built
- Kahn-style topological sort with cycle rejection [DA-1]; Web Audio orders its graph similarly [DA-2].
- Audition crossfade 5 ms (≥ 16 samples); HPF slope crossfade 20 ms. Raw vs processed copies of one signal are highly correlated, so an equal-gain (linear) fade is the right law; equal-power applies to uncorrelated sources (general practice; DAFX / Reiss & McPherson not verified here).
- Open item: the review page should state whether Raw vs Filtered are level-matched, per [DA-3].
