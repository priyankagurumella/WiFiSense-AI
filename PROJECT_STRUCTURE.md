# Project Structure

The following is the intended layout. Create folders as their phase begins; this foundation adds no empty directories and implements no algorithms.

```text
WiFiSense-AI/
├── README.md
├── DEVELOPMENT_PLAN.md
├── PROJECT_STRUCTURE.md
├── .gitignore
├── pyproject.toml                 # Python package metadata and pinned tooling/dependencies
├── configs/                       # Versioned experiment and application configuration
├── data/
│   ├── raw/                       # Immutable source recordings; never commit
│   ├── interim/                   # Validated/converted data; never commit
│   ├── processed/                 # Derived arrays/features; never commit by default
│   └── manifests/                 # Dataset provenance, license notes, schemas, split IDs
├── docs/                          # Data cards, design, protocol, API and user documentation
├── experiments/
│   └── runs/<run_id>/             # run.json and run artifacts
├── models/                        # Locally trained checkpoints; never commit
├── notebooks/                     # Exploration only; promote stable logic to src/
├── reports/                       # Evaluation summaries and final report assets
├── src/wifisense/
│   ├── data/                      # Canonical records, dataset adapters, validation
│   ├── preprocessing/             # Cleaning and transformations
│   ├── signal/                    # Signal analysis and feature extraction
│   ├── tasks/                     # Task labels/interfaces
│   ├── training/                  # Training and model selection
│   ├── evaluation/                # Splits, metrics, comparisons, error analysis
│   ├── inference/                 # Reusable prediction pipeline, independent of API
│   └── common/                    # Shared config, logging, utilities
├── services/api/                  # FastAPI boundary; calls reusable inference components
├── frontend/                      # React + TypeScript + Plotly application
└── tests/
    ├── unit/                      # Component tests
    ├── integration/               # Data-to-evaluation and API checks
    └── fixtures/                  # Small synthetic fixtures; no licensed recordings
```

## Canonical CSI data contract

Dataset adapters translate source formats into a canonical recording representation. Keep source files immutable and retain a source-relative identifier so each canonical record can be traced to its origin.

Each recording has metadata plus a time-ordered CSI sample array. The initial logical shape is **`[packet, receive_antenna, transmit_stream, subcarrier, component]`**, where `component` is either complex CSI or an explicitly represented real/imaginary pair. Adapters declare which representation they emit; do not silently discard phase or amplitude. Use a documented numeric type and retain native sample values unless conversion is recorded.

Required metadata: `dataset_id`, `dataset_version`, `recording_id`, source-relative path or source key, stable `participant_id`/group key when available, `session_id` and `location_id` when available, task/label references, packet timestamps (with units and clock basis), sampling/channel details when known, dimensions, component representation, and quality/validation notes. Labels are separate timestamped or interval annotations referencing the recording, with explicit vocabulary and provenance. Missing values must be explicit; never invent IDs or sampling rates. Record unknown fields as unknown rather than guessing.

The canonical contract is logical rather than a mandated storage encoding. An adapter may read native files and expose canonical records without duplicating all data. Validation checks dimensions, timestamp order or documented irregularities, finite values, metadata completeness, label references, and source traceability, returning actionable errors.

## Dataset adapter interface

Each dataset adapter handles source-specific parsing only and exposes equivalent operations:

- `describe(source)`: identify dataset/version and return provenance, license/access metadata, and available recordings without changing source files.
- `list_recordings(source)`: enumerate stable source recording keys and available group/label metadata.
- `read_recording(source, recording_key)`: return the canonical recording and annotations, preserving source identity.
- `validate(recording)`: report schema and data-quality issues without silently repairing them.

Adapters must not perform task-specific windowing, learned preprocessing, train/test splitting, or model logic. Those belong to shared pipeline stages. Dataset manifests record adapter/schema version and conversion decisions. New adapters should be checked against the same synthetic canonical fixtures.

## Leakage-safe splitting and preprocessing

Create a split manifest before window generation. Group by participant for participant-independent evaluation; if not feasible or IDs are absent, group by session, then recording, and state the weaker generalization claim. All recordings and windows belonging to a group stay in exactly one partition. Never randomly split windows from the same recording across train/validation/test. Freeze exact group and recording IDs, split seed/rule, and manifest checksum. Keep the final test partition untouched until the protocol is frozen.

Any transform that estimates values from data (for example scaling, imputation, feature selection, dimensionality reduction, or learned denoising) is fitted on training data only. Persist fitted parameters with the run and apply them unchanged to validation/test and inference. Stateless operations can be shared, but their configuration and order are recorded. Threshold/model selection uses training and validation only.

## Experiment run manifest

Use one JSON file at `experiments/runs/<run_id>/run.json`. Keep values explicit and serialize arrays/artifacts as relative paths rather than embedding large data. Minimum fields:

```json
{
  "schema_version": "1.0",
  "run_id": "2026-01-15_activity_baseline_seed-17",
  "created_utc": "2026-01-15T10:30:00Z",
  "task": "activity_recognition",
  "dataset": {
    "dataset_id": "dataset-name",
    "version": "source-version-or-date",
    "license_reference": "data/manifests/dataset-name.md",
    "source_checksums": {"recording-key": "sha256:..."}
  },
  "split": {
    "strategy": "group_by_participant",
    "seed": 17,
    "manifest": "split.json",
    "manifest_sha256": "..."
  },
  "preprocessing": {
    "config": "preprocessing.json",
    "fit_partition": "train",
    "fitted_parameters": "preprocessor.json"
  },
  "model": {"family": "project-trained-from-scratch", "config": "model.json"},
  "random_seeds": {"python": 17, "numpy": 17, "torch": 17},
  "code": {"git_commit": "...", "dirty_worktree": false},
  "environment": {"python": "3.12.x", "dependency_lock": "..."},
  "metrics": {"validation": {}, "test": {}},
  "artifacts": {"checkpoint": "checkpoint.pt", "plots": []},
  "notes": ""
}
```

The example is a schema sketch, not a claim that these files or runs exist. Record unavailable seeds/fields explicitly as null with a reason; never fabricate them. Test metrics remain empty until frozen final evaluation. Store license details and human-readable split membership in separate referenced manifests.

## Future API recording and results workflow

The initial API works with prerecorded recordings. A client lists available recordings or submits/selects a recording plus task and supported trained model/version. The service validates format, metadata, size, and task compatibility; records a request ID and provenance; passes the canonical recording through the same versioned preprocessing/inference path; then returns a job/result ID. Results expose status, predictions or estimates, confidence/uncertainty when supported, model and preprocessing versions, warnings, and links to plots/summary metadata. The frontend can list recordings, submit inference, poll result status, and display plots and metrics.

Keep uploaded/source recordings separate from derived results and apply dataset access/retention rules. Do not expose training or evaluation endpoints as production inference. Any future live hardware source should adapt packets into the same canonical sample/metadata contract; streaming buffers, latency, and calibration are separate extensions.

## Folder responsibilities

- **`configs/`** — Reviewable experiment parameters; avoid hidden defaults.
- **`data/`** — Local data lifecycle. Manifests capture provenance, license, checksums, schema, and permitted handling. Never commit third-party CSI recordings.
- **`docs/`** — Dataset cards, design decisions, evaluation protocol, limitations, and operating instructions.
- **`experiments/runs/`** — Per-run manifest, config snapshots, and summaries; artifacts are referenced and generated outputs ignored as appropriate.
- **`models/`** — Checkpoints produced by this project with configs and provenance.
- **`notebooks/`** — Exploration only; canonical implementations belong in `src/`.
- **`reports/`** — Exported visualizations and summaries labeled with dataset and evaluation conditions.
- **`src/wifisense/data/`** — Dataset-specific parsing mapped into a shared contract.
- **`src/wifisense/preprocessing/` and `signal/`** — Cleaning and signal transformations/features as explicit reproducible stages.
- **`src/wifisense/training/` and `evaluation/`** — Training/model selection separated from frozen evaluation and metric reporting.
- **`src/wifisense/inference/`** — Reusable prediction pipeline callable by scripts or API without training workflows.
- **`services/api/`** — Thin service boundary; research logic stays in reusable packages.
- **`frontend/`** — Visualization and user interaction through documented API endpoints.
- **`tests/`** — Unit/integration checks with synthetic fixtures, no restricted recordings or network requirement.
