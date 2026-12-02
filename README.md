# WiFiSense AI

WiFiSense AI is an original research and engineering project for studying human sensing from Wi-Fi Channel State Information (CSI). The initial phase uses prerecorded public datasets; no physical CSI hardware is available yet.

The project will develop its own ingestion, preprocessing, signal analysis, features, and models. Public datasets will be used only when their terms permit the intended use. We will not copy source code or use pretrained model weights. Dataset licenses and attribution obligations must be recorded before data is added.

## Scope and claims

Planned tasks include human presence detection, human activity recognition, and experimental breathing-rate estimation. Breathing-rate work is exploratory and must be reported with uncertainty. Results on prerecorded data are dataset-specific research results; they do not demonstrate real-world sensing or performance on unvalidated hardware.

## Technology and installation

The current Python package targets Python 3.12 and declares NumPy as its only runtime dependency. SciPy, Pandas, PyTorch, Scikit-learn, FastAPI, and frontend packages are planned technologies, not current package dependencies.

From the project folder in Windows PowerShell, create and activate a virtual environment, then install the local project in editable mode:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e .
```

The declared NumPy constraint is `numpy>=1.26,<3.0`. To run the standard-library unit tests and examples after installation:

```powershell
python -m unittest discover -s tests -v
python examples\load_synthetic_recording.py
python examples\process_synthetic_csi.py
```

The package installation does not download datasets. Synthetic recordings are software fixtures only and do not represent real Wi-Fi measurements.

## Architecture and reproducibility

Dataset adapters map source formats to the canonical CSI record defined in [PROJECT_STRUCTURE.md](PROJECT_STRUCTURE.md). Research stages separate ingestion, preprocessing, signal analysis, task definitions, training, evaluation, and reusable inference. FastAPI will provide recording/result workflows and call inference components; the React + TypeScript frontend will present recordings and results.

Evaluation groups participants (or sessions/recordings when participant IDs are unavailable) before windowing. All segments from a group remain in one partition. Any data-dependent preprocessing is fitted on training data only and then applied unchanged elsewhere. Each run records dataset provenance, split manifest, configuration, seeds, software/code versions, metrics, and artifact paths in a `run.json` manifest. See [DEVELOPMENT_PLAN.md](DEVELOPMENT_PLAN.md) for staged work and evaluation gates.

## CSI windowing

`wifisense.windowing.window_recording()` divides a validated CSI recording into fixed packet-length segments with a configurable stride. The `drop` policy omits a partial trailing candidate; `error` rejects it. If no full window can be produced, the function raises an error rather than silently returning no windows. Windowing preserves source IDs and timestamps and records inclusive and exclusive source packet bounds. It is data preparation only; it does not recognize human activities. The included windowing example uses synthetic software-test values, not real Wi-Fi measurements.

## Dataset discovery and validation

Run a synthetic inspection example from the project folder:

```powershell
python examples\inspect_synthetic_dataset.py
```

It creates a clearly labeled synthetic fixture under the ignored `reports/generated/` directory and writes a JSON manifest there. To inspect a user-provided directory without creating the demo fixture, pass `--dataset-root` and optionally `--output`:

```powershell
python examples\inspect_synthetic_dataset.py --dataset-root D:\datasets\my-csi --output reports\generated\my-csi-manifest.json
```

The report inventories relative file paths, normalized extensions, sizes, empty/unreadable files, and extension counts. Provenance fields default to `unknown` or `not_provided`; recording access permission is never inferred. The manifest contains an ISO 8601 inspection time, inventory, warnings/errors, and validation summary. Absolute dataset-root paths are not written to it.

File discovery is not CSI parsing: no file extension is assumed to contain CSI, and arbitrary binary files are never parsed. To validate loaded recordings, an existing dataset adapter must first produce canonical `CSIRecording` objects; pass them to `inspect_dataset_directory(..., loaded_recordings={relative_path: recording})`. Validation then checks the canonical five-axis format, values, metadata, component representation, timestamp count/order, and duplicates. No dataset-specific format, labels, license, or access permission is inferred by this utility.

## Data handling and limitations

Keep large or restricted datasets and generated artifacts out of Git. Maintain dataset manifests and follow source access, attribution, retention, and redistribution terms. CSI varies across hardware, firmware, bandwidth, room, placement, and people. Public recordings may be small or staged. Breathing-rate estimation also depends on sampling quality and ground truth. Hardware validation is a separate future phase; prerecorded-data results must not be presented as validated live sensing.

## Development status

Foundation only. Algorithms, datasets, trained models, backend, and frontend have not yet been implemented.
