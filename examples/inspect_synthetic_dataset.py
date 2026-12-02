"""Create and inspect an explicitly synthetic software-test dataset fixture."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from wifisense.data import inspect_dataset_directory, write_dataset_manifest
from wifisense.data.synthetic import make_synthetic_recording


def _make_demo_dataset(directory: Path) -> None:
    """Write one generated canonical fixture as JSON; it is not a CSI file adapter."""
    directory.mkdir(parents=True, exist_ok=True)
    recording = make_synthetic_recording(packet_count=3, rx_count=1, tx_count=1,
                                         subcarrier_count=2, recording_id="synthetic-demo")
    fixture = {
        "notice": "Synthetic software-test fixture only; not a real Wi-Fi measurement.",
        "canonical_shape": [3, 1, 1, 2, 2],
        "recording_id": recording.metadata["recording_id"],
        "timestamps_seconds": list(recording.timestamps),
        "csi": recording.csi,
    }
    (directory / "synthetic-recording.json").write_text(
        json.dumps(fixture, indent=2) + "\n", encoding="utf-8"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Inventory a dataset directory without parsing its files.")
    parser.add_argument("--dataset-root", type=Path,
                        help="Existing dataset directory; defaults to a generated synthetic fixture.")
    parser.add_argument("--output", type=Path, default=Path("reports/generated/dataset_inspection_manifest.json"),
                        help="Manifest output path (default: reports/generated/dataset_inspection_manifest.json).")
    args = parser.parse_args()

    if args.dataset_root is None:
        root = Path("reports/generated/synthetic_inspection_dataset")
        _make_demo_dataset(root)
        dataset_name = "synthetic-inspection-demo"
        print("Synthetic software fixture only; not a real Wi-Fi measurement.")
    else:
        root = args.dataset_root
        dataset_name = root.name

    root_resolved = root.resolve()
    output_resolved = args.output.resolve()
    if output_resolved == root_resolved or root_resolved in output_resolved.parents:
        parser.error("manifest output must be outside the dataset root to keep source data untouched")

    manifest = inspect_dataset_directory(
        root,
        dataset_name=dataset_name,
        provenance={
            "dataset_source": "synthetic software fixture" if args.dataset_root is None else "unknown",
            "dataset_version": "1" if args.dataset_root is None else "unknown",
            "license": "not_applicable_synthetic_fixture" if args.dataset_root is None else "not_provided",
            "access_permission_status": "not_applicable_synthetic_fixture" if args.dataset_root is None else "not_provided",
            "collection_description": "Generated for software inspection example; not measured over Wi-Fi"
            if args.dataset_root is None else "not_provided",
            "citation_or_source_url": "not_provided",
        },
    )
    output = write_dataset_manifest(manifest, args.output)
    summary = manifest["summary"]
    print(f"Files discovered: {summary['total_discovered_files']}")
    print(f"Files by extension: {summary['files_by_extension']}")
    print(f"Unrecognized formats: {summary['unrecognized_files']}")
    print("Discovery does not parse files or establish that they contain CSI.")
    print(f"Manifest written: {output}")


if __name__ == "__main__":
    main()
