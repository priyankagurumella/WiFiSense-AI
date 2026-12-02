# WiFiSense AI

**An academic research prototype for studying human sensing from Wi-Fi Channel State Information (CSI).**

WiFiSense AI provides foundational software for validating canonical CSI recordings, processing signals, creating fixed-length windows, and inventorying dataset files. The repository currently uses synthetic software fixtures for its examples; these are not real Wi-Fi measurements.

> **Research status:** This project does not yet include a real CSI dataset, dataset-specific file parser, trained model, inference service, or hardware integration. Results from prerecorded datasets, when available, will be dataset-specific and will not establish performance on unvalidated hardware.

## Contents

- [Current status](#current-status)
- [Implemented features](#implemented-features)
- [Planned features](#planned-features)
- [Research scope and limitations](#research-scope-and-limitations)
- [Requirements and installation](#requirements-and-installation)
- [Quick start](#quick-start)
- [Dataset inspection](#dataset-inspection)
- [Tests](#tests)
- [Architecture and reproducibility](#architecture-and-reproducibility)
- [Dataset handling and audit](#dataset-handling-and-audit)
- [Project documentation](#project-documentation)

## Current status

This repository is an early research and engineering foundation. It contains reusable CSI data validation, basic signal-processing operations, fixed-packet windowing, dataset file inventory and manifest generation, and synthetic examples and unit tests.

No physical CSI hardware is currently available for this project. No real or restricted CSI dataset is included in the repository. Dataset access, terms, attribution, storage, and permitted use must be reviewed before data are added or used.

## Implemented features

- **Canonical CSI record validation:** checks the five-axis data shape, component representation, required metadata, finite numeric values, and strictly increasing packet timestamps.
- **Signal operations:** extracts amplitude and phase from real/imaginary CSI; unwraps phase; applies z-score normalization and a moving average; and calculates packet-axis summary statistics. These operations require real/imaginary component pairs for CSI extraction.
- **CSI windowing:** divides a validated recording into fixed packet-count windows with configurable stride and `drop` or `error` handling for an incomplete trailing candidate. Windowing preserves timestamps and source packet bounds. It does not assign activity labels or recognize activities.
- **Dataset file inventory:** reports relative paths, extensions, sizes, empty or unreadable files, and extension counts. It does not infer CSI formats or parse arbitrary dataset files.
- **Loaded-recording validation and JSON manifests:** validates canonical recordings supplied by a caller and produces a JSON inspection manifest.
- **Synthetic software fixtures:** provides small generated recordings for examples and tests. They are not real CSI measurements.

## Planned features

The project plan includes:

- Source-specific dataset adapters and exploratory data analysis.
- Configurable preprocessing and leakage-safe group splits.
- Classical baselines and, if justified by the data, models trained from scratch.
- Frozen evaluation, metrics, error analysis, and reproducible run manifests.
- Reusable inference components, followed by a prerecorded-data API and dashboard.

Human presence detection, human activity recognition, and experimental breathing-rate estimation are research goals, not implemented prediction features. SciPy, Pandas, Scikit-learn, PyTorch, FastAPI, and frontend packages are planned technologies; they are not current runtime dependencies.

## Research scope and limitations

The initial research direction uses prerecorded datasets when their access and usage terms permit. Dataset licenses, attribution, access permissions, retention requirements, and redistribution restrictions must be documented before data are added.

CSI measurements vary with hardware, firmware, bandwidth, room, device placement, and participants. A result on one prerecorded dataset must not be presented as evidence of generalization to other environments or as validated real-world sensing.

Breathing-rate estimation is exploratory. It requires suitable sampling quality and defensible reference labels, and any estimates must be reported with uncertainty. No breathing-rate estimator is currently implemented. Hardware validation is a separate future phase.

## Requirements and installation

The package requires **Python 3.12** (`>=3.12,<3.13`) and declares **NumPy** (`>=1.26,<3.0`) as its only runtime dependency. Installation does not download datasets.

Run these commands from the project folder in Windows PowerShell.

Create a virtual environment:

```powershell
py -3.12 -m venv .venv
```

Activate it:

```powershell
.\.venv\Scripts\Activate.ps1
```

Upgrade pip:

```powershell
python -m pip install --upgrade pip
```

Install the project in editable mode:

```powershell
python -m pip install -e .
```

## Quick start

With the virtual environment activated and the project installed, load a synthetic canonical recording:

```powershell
python examples\load_synthetic_recording.py
```

Process synthetic CSI to demonstrate amplitude, phase, smoothing, and summary features:

```powershell
python examples\process_synthetic_csi.py
```

Create packet windows from a synthetic recording:

```powershell
python examples\window_synthetic_csi.py
```

All values produced by these examples are synthetic software-test values, not measurements captured over Wi-Fi.

## Dataset inspection

Run the inspection example without arguments to generate a clearly labeled synthetic fixture and JSON manifest under `reports/generated/`:

```powershell
python examples\inspect_synthetic_dataset.py
```

To inventory an existing dataset directory, pass its path and choose an output path outside that dataset:

```powershell
python examples\inspect_synthetic_dataset.py --dataset-root D:\datasets\my-csi --output reports\generated\my-csi-manifest.json
```

The manifest reports relative file paths, normalized extensions, file sizes, empty and unreadable files, extension counts, warnings, errors, and a validation summary. Provenance values default to `unknown` or `not_provided`; the utility does not infer access permission. Absolute dataset-root paths are not included in the manifest.

**Inventory is not CSI parsing.** The tool does not assume an extension identifies CSI and does not parse arbitrary file contents. To validate a loaded recording, a dataset adapter must first convert it to the canonical `CSIRecording` representation and provide it to the inspection function. No dataset-specific parser is currently included.

## Tests

After installation, run the unit test suite with Python's standard-library test runner:

```powershell
python -m unittest discover -s tests -v
```

The suite uses synthetic fixtures and does not require restricted recordings or network access.

## Architecture and reproducibility

Dataset adapters are intended to translate source formats to the canonical CSI record described in [PROJECT_STRUCTURE.md](PROJECT_STRUCTURE.md). The logical array shape is `[packet, receive antenna, transmit stream, subcarrier, component]`; the component axis represents either complex CSI or an explicit real/imaginary pair. Source-specific parsing is not yet implemented.

The planned research flow separates ingestion, preprocessing, signal analysis, task definitions, training, evaluation, and reusable inference. Any future evaluation should assign participants (or the strongest available session or recording group) to partitions before windowing. All windows from a group should remain in one partition, and any data-dependent preprocessing should be fitted on training data only.

Future experiment manifests are intended to record dataset provenance, split membership, configuration, seeds, software and code versions, metrics, and artifact paths. The FastAPI service and React + TypeScript frontend described in the project design are planned components; neither is implemented.

## Dataset handling and audit

Keep large or restricted datasets and generated artifacts out of version control. Preserve source recordings as required by their terms, and document provenance, license, attribution, access, retention, and redistribution conditions.

The candidate-dataset review and its evidence, unknowns, access status, and provisional recommendation are in [docs/DATASET_AUDIT.md](docs/DATASET_AUDIT.md). That audit does not indicate that access has been approved or that any restricted data has been acquired or used.

## Project documentation

- [Development plan](DEVELOPMENT_PLAN.md): phases, evaluation gates, and leakage controls.
- [Project structure](PROJECT_STRUCTURE.md): canonical CSI contract, intended package layout, and reproducibility design.
- [Dataset audit](docs/DATASET_AUDIT.md): official-source review of candidate datasets and outstanding questions.
