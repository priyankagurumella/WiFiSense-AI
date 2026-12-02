# Development Plan

This plan is scoped for a final-year major project: a reproducible offline research prototype with a small, defensible set of results. It stages data understanding and evaluation design before model complexity. Adjust durations to the academic calendar while preserving the gates.

## Phases and deliverables

1. **Scope and dataset audit (Weeks 1-2)** — Define tasks, measures, ethics considerations, and a dataset selection rubric. Inspect official documentation and license; record provenance, format, labels, collection setup, limitations, and permitted use. Do not acquire data until terms and storage requirements are understood.
2. **Data contract and ingestion (Weeks 3-4)** — Specify the canonical CSI record and adapter interface in `PROJECT_STRUCTURE.md`. Implement adapters, manifests, validation reports, and clear failures. Keep source data immutable.
3. **Preprocessing and exploratory analysis (Weeks 5-7)** — Implement configurable cleaning and transformations. Assess missingness, sampling, labels, and domain variation. Define group-aware splits before windowing or fitting transforms.
4. **Classical baselines (Weeks 8-10)** — Define simple signal/statistical features and train Scikit-learn baselines for one primary task. Compare against a trivial baseline. Save run manifests and artifacts.
5. **Model study (Weeks 11-13)** — Train a small PyTorch model from scratch only if baseline and data volume justify it. Compare with the same frozen splits; conduct a limited ablation or error analysis. Do not use pretrained weights or copied source code.
6. **Research extensions (Weeks 14-15)** — Consider breathing-rate estimation only if data has suitable sampling and defensible reference labels. Otherwise prioritize robustness and error analysis.
7. **Application integration (Weeks 16-17)** — Add FastAPI workflows for listing recordings/results and submitting prerecorded recordings for supported inference, then a React + TypeScript dashboard. Keep research/training separate from serving. Document that this prototype consumes prerecorded data.
8. **Evaluation and submission (Weeks 18-20)** — Run the frozen evaluation protocol, summarize limitations and reproducibility, verify automated tests, complete documentation, and prepare the report/demo. Do not imply hardware validation.

## Evaluation and leakage controls

- Choose metrics for the task; report class balance and per-class performance where applicable.
- Assign participant/session groups to partitions before creating windows. A participant must not cross partitions for a participant-independent result. If participant IDs are unavailable, use the strongest available session/recording group and disclose the limitation.
- Keep all windows and derived segments from one source recording in one partition. Overlapping windows must never cross partitions.
- Freeze and record exact group IDs for train, validation, and final test. Keep the final test set untouched during feature/model selection; use validation for decisions.
- Fit any data-dependent preprocessing (scaling, imputation, feature selection, dimensionality reduction, learned denoising, or similar) on training data only. Apply the fitted transform unchanged to validation, test, and inference data. Stateless transforms may be applied consistently, but their parameters and order must be recorded.
- Fit models and select thresholds using training/validation only. Do not use test metrics to make design choices.
- Compare with a simple baseline; report variability across seeds or folds when feasible.
- Record dataset version/checksums, split IDs and grouping policy, preprocessing configuration and fit scope, seed, software versions, Git revision, metrics, and artifact paths in each run manifest.
- Track failure cases and domain differences. Do not claim generalization beyond the evaluated data.

## Experiment tracking

Use one self-contained `run.json` per run under `experiments/runs/<run_id>/`, with artifacts stored alongside it or referenced by relative paths. Required fields and an example are defined in `PROJECT_STRUCTURE.md`. Keep manifests and small summaries versionable where appropriate; generated checkpoints and large outputs remain ignored by Git.

## Quality gates

- A dataset is approved for project use only after official terms, attribution, access, and redistribution conditions are documented.
- No result is accepted without a reproducible split, baseline comparison, and run manifest.
- No deployment or real-world sensing claim is made without testing intended hardware and environment.
- Breathing-rate estimates remain experimental unless ground truth and signal quality support meaningful evaluation.

## Out of scope for the initial project

Collecting new hardware data, production deployment, multi-site generalization claims, extensive model searches, and redistribution of third-party recordings. Revisit hardware acquisition as a separately planned validation stage.
