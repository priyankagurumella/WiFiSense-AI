"""Read-only dataset file inventory and loaded-CSI quality reports.

Discovery records filesystem metadata only. It never guesses that a file is
CSI and never parses source file contents. Parsed recordings may be supplied
separately by a dataset adapter for canonical contract validation.
"""

from __future__ import annotations

from datetime import datetime, timezone
import math
import numbers
import os
from pathlib import Path
from pathlib import PureWindowsPath
from typing import Any, Mapping

from .csi import CSIRecording, RecordingValidationError, validate_recording


class DatasetInspectionError(ValueError):
    """Raised when dataset inspection arguments or the root directory are invalid."""


PROVENANCE_DEFAULTS = {
    "dataset_source": "unknown",
    "dataset_version": "unknown",
    "license": "not_provided",
    "access_permission_status": "not_provided",
    "collection_description": "not_provided",
    "citation_or_source_url": "not_provided",
}


def validate_loaded_recording(recording: CSIRecording) -> dict[str, Any]:
    """Return a quality report for a recording already parsed by an adapter.

    Uses the project's canonical validator for dimensions, non-empty values,
    finite CSI, metadata, and component consistency, then reports timestamp
    count, monotonicity, and duplicates explicitly for audit visibility.
    """
    errors: list[str] = []
    try:
        validate_recording(recording)
        contract_valid = True
    except RecordingValidationError as exc:
        contract_valid = False
        errors.append(str(exc))

    try:
        shape = tuple(int(size) for size in recording.csi.shape) if hasattr(
            recording.csi, "shape"
        ) else _nested_shape(recording.csi)
        dimensions_valid = len(shape) == 5
        non_empty = dimensions_valid and all(size > 0 for size in shape)
    except (TypeError, ValueError, AttributeError, IndexError):
        shape = None
        dimensions_valid = False
        non_empty = False

    timestamps = recording.timestamps if isinstance(recording, CSIRecording) else ()
    try:
        timestamp_values = [_scalar(value) for value in timestamps]
        count_matches = shape is not None and len(timestamp_values) == shape[0]
        numeric_finite = all(
            isinstance(value, numbers.Real) and not isinstance(value, bool) and math.isfinite(value)
            for value in timestamp_values
        )
        duplicates = any(
            timestamp_values[index] == timestamp_values[index - 1]
            for index in range(1, len(timestamp_values))
        )
        monotonic = numeric_finite and all(
            timestamp_values[index] > timestamp_values[index - 1]
            for index in range(1, len(timestamp_values))
        )
    except (TypeError, ValueError, OverflowError):
        count_matches = numeric_finite = monotonic = False
        duplicates = False

    checks = {
        "canonical_contract": contract_valid,
        "five_dimensions": dimensions_valid,
        "non_empty_dimensions": non_empty,
        "timestamp_count_matches_packets": count_matches,
        "timestamps_finite_and_monotonic": monotonic,
        "duplicate_timestamps": not duplicates,
    }
    if not count_matches and "timestamp count" not in " ".join(errors).lower():
        errors.append("timestamp count does not match CSI packet count")
    if duplicates:
        errors.append("timestamps contain duplicates")
    elif not monotonic and numeric_finite:
        errors.append("timestamps are not strictly increasing")
    valid = all(checks[key] for key in checks)
    return {
        "valid": valid,
        "shape": list(shape) if shape is not None else None,
        "axis_order": ["packet", "rx", "tx", "subcarrier", "component"] if dimensions_valid else None,
        "checks": checks,
        "errors": errors,
        "warnings": [],
    }


def _scalar(value: Any) -> Any:
    item = getattr(value, "item", None)
    return item() if callable(item) else value


def _nested_shape(value: Any) -> tuple[int, ...]:
    if value is None or isinstance(value, (str, bytes, bytearray)):
        raise ValueError("not a rectangular array")
    if not hasattr(value, "__len__") or not hasattr(value, "__getitem__"):
        return ()
    length = len(value)
    if length == 0:
        return (0,)
    children = [_nested_shape(value[index]) for index in range(length)]
    if any(child != children[0] for child in children[1:]):
        raise ValueError("ragged CSI dimensions")
    return (length,) + children[0]


def _file_error(exc: OSError) -> str:
    """Avoid embedding absolute paths from OS exception messages in manifests."""
    reason = getattr(exc, "strerror", None) or "filesystem operation failed"
    return f"{type(exc).__name__}: {reason}"


def inspect_dataset_directory(
    dataset_root: str | os.PathLike[str],
    *,
    dataset_name: str | None = None,
    provenance: Mapping[str, str] | None = None,
    loaded_recordings: Mapping[str, CSIRecording] | None = None,
) -> dict[str, Any]:
    """Inventory files below a directory and return a JSON-ready manifest.

    Paths in the manifest are relative POSIX paths. By default no file format
    readers are registered, so non-empty files are reported as unrecognized;
    extension alone never means that a file contains CSI. Keys in
    ``loaded_recordings`` are relative paths for recordings parsed elsewhere.
    Symlinks are inventoried but never followed.
    """
    root = Path(dataset_root)
    if not root.exists():
        raise DatasetInspectionError("dataset_root does not exist")
    if not root.is_dir():
        raise DatasetInspectionError("dataset_root must be a directory")
    try:
        root = root.resolve(strict=True)
    except OSError as exc:
        raise DatasetInspectionError(f"cannot access dataset_root: {_file_error(exc)}") from exc

    supplied_provenance = dict(provenance or {})
    unknown_fields = set(supplied_provenance) - set(PROVENANCE_DEFAULTS)
    if unknown_fields:
        raise DatasetInspectionError(
            "unsupported provenance fields: " + ", ".join(sorted(unknown_fields))
        )
    resolved_provenance: dict[str, str] = {}
    for field, default in PROVENANCE_DEFAULTS.items():
        value = supplied_provenance.get(field, default)
        if not isinstance(value, str):
            raise DatasetInspectionError(f"provenance.{field} must be a string")
        value = value.strip() or default
        if Path(value).is_absolute() or PureWindowsPath(value).is_absolute():
            raise DatasetInspectionError(
                f"provenance.{field} must not contain an absolute local path"
            )
        resolved_provenance[field] = value

    loaded = {_normalize_relative_key(key): value for key, value in (loaded_recordings or {}).items()}
    inventory: list[dict[str, Any]] = []
    errors: list[dict[str, str]] = []
    warnings: list[dict[str, str]] = []
    extension_counts: dict[str, int] = {}

    def on_walk_error(exc: OSError) -> None:
        errors.append({"path": ".", "detail": _file_error(exc)})

    try:
        walker = os.walk(root, topdown=True, followlinks=False, onerror=on_walk_error)
        for current, directories, filenames in walker:
            current_path = Path(current)
            kept_directories = []
            for dirname in sorted(directories):
                directory = current_path / dirname
                if directory.is_symlink():
                    relative = directory.relative_to(root).as_posix()
                    warnings.append({"path": relative, "detail": "directory symlink not followed"})
                else:
                    kept_directories.append(dirname)
            directories[:] = kept_directories

            for filename in sorted(filenames):
                file_path = current_path / filename
                relative = file_path.relative_to(root).as_posix()
                suffix = file_path.suffix.lower() or "[no_extension]"
                extension_counts[suffix] = extension_counts.get(suffix, 0) + 1
                try:
                    stat = file_path.lstat()
                    is_link = file_path.is_symlink()
                    size = stat.st_size
                    if is_link:
                        entry = {
                            "relative_path": relative,
                            "extension": suffix,
                            "size_bytes": size,
                            "inspection_status": "skipped_symlink",
                            "supported_format": None,
                            "error": None,
                            "warning": "file symlink not followed or parsed",
                        }
                        warnings.append({"path": relative, "detail": entry["warning"]})
                    else:
                        # Probe access without reading any bytes; metadata inventory
                        # should report permission failures without parsing payloads.
                        with file_path.open("rb"):
                            pass
                    if not is_link and size == 0:
                        entry = {
                            "relative_path": relative,
                            "extension": suffix,
                            "size_bytes": 0,
                            "inspection_status": "empty_file",
                            "supported_format": None,
                            "error": None,
                            "warning": "file is empty",
                        }
                        warnings.append({"path": relative, "detail": entry["warning"]})
                    elif not is_link:
                        entry = {
                            "relative_path": relative,
                            "extension": suffix,
                            "size_bytes": size,
                            "inspection_status": "unrecognized_format",
                            "supported_format": None,
                            "error": None,
                            "warning": "file contents were not parsed; no adapter format is registered",
                        }
                        warnings.append({"path": relative, "detail": entry["warning"]})
                    if relative in loaded and not is_link:
                        report = validate_loaded_recording(loaded[relative])
                        entry["supported_format"] = "canonical_CSIRecording"
                        entry["inspection_status"] = "loaded_valid" if report["valid"] else "loaded_invalid"
                        entry["validation"] = report
                        entry["warning"] = None
                except OSError as exc:
                    entry = {
                        "relative_path": relative,
                        "extension": suffix,
                        "size_bytes": None,
                        "inspection_status": "unreadable",
                        "supported_format": None,
                        "error": _file_error(exc),
                        "warning": None,
                    }
                    errors.append({"path": relative, "detail": entry["error"]})
                inventory.append(entry)
    except OSError as exc:
        errors.append({"path": ".", "detail": _file_error(exc)})

    inventory.sort(key=lambda entry: entry["relative_path"])
    loaded_reports = [entry["validation"] for entry in inventory if "validation" in entry]
    valid_count = sum(report["valid"] for report in loaded_reports)
    invalid_count = len(loaded_reports) - valid_count
    discovered = len(inventory)
    resolved_name = dataset_name.strip() if isinstance(dataset_name, str) and dataset_name.strip() else root.name
    if Path(resolved_name).is_absolute() or PureWindowsPath(resolved_name).is_absolute():
        raise DatasetInspectionError("dataset_name must be a name, not an absolute local path")
    return {
        "manifest_schema_version": "1.0",
        "dataset": {
            "name": resolved_name,
            "root_reference": root.name,
            "provenance": resolved_provenance,
        },
        "inspection_timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "summary": {
            "total_discovered_files": discovered,
            "files_by_extension": dict(sorted(extension_counts.items())),
            "empty_files": sum(item["inspection_status"] == "empty_file" for item in inventory),
            "unrecognized_files": sum(item["inspection_status"] == "unrecognized_format" for item in inventory),
            "unreadable_files": sum(item["inspection_status"] == "unreadable" for item in inventory),
            "loaded_recordings": len(loaded_reports),
            "valid_loaded_recordings": valid_count,
            "invalid_loaded_recordings": invalid_count,
        },
        "inventory": inventory,
        "validation_summary": {
            "recordings_checked": len(loaded_reports),
            "valid_recordings": valid_count,
            "invalid_recordings": invalid_count,
        },
        "warnings": warnings,
        "errors": errors,
    }


def _normalize_relative_key(value: str) -> str:
    if not isinstance(value, str) or not value:
        raise DatasetInspectionError("loaded recording keys must be non-empty relative paths")
    path = Path(value)
    if path.is_absolute() or ".." in path.parts:
        raise DatasetInspectionError("loaded recording keys must remain relative to the dataset root")
    return path.as_posix()


def write_dataset_manifest(manifest: Mapping[str, Any], output_path: str | os.PathLike[str]) -> Path:
    """Write a stable, readable UTF-8 JSON manifest without touching source files."""
    import json

    output = Path(output_path)
    try:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(manifest, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
                          encoding="utf-8")
    except (OSError, TypeError, ValueError) as exc:
        if isinstance(exc, OSError):
            detail = _file_error(exc)
        else:
            detail = str(exc)
        raise DatasetInspectionError(f"cannot write dataset manifest: {detail}") from exc
    return output
