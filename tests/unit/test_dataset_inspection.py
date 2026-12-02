import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from wifisense.data import (
    CSIRecording,
    DatasetInspectionError,
    inspect_dataset_directory,
    validate_loaded_recording,
    write_dataset_manifest,
)
from wifisense.data.synthetic import make_synthetic_recording


class DatasetInspectionTests(unittest.TestCase):
    def test_empty_dataset_directory(self):
        with tempfile.TemporaryDirectory() as temp:
            manifest = inspect_dataset_directory(temp)
        self.assertEqual(manifest["summary"]["total_discovered_files"], 0)
        self.assertEqual(manifest["inventory"], [])
        self.assertEqual(manifest["summary"]["files_by_extension"], {})

    def test_nested_files_extensions_empty_and_unrecognized_inventory(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "nested" / "deeper").mkdir(parents=True)
            (root / "root.CSV").write_text("a,b\n1,2\n", encoding="utf-8")
            (root / "nested" / "deeper" / "capture.bin").write_bytes(b"opaque bytes")
            (root / "nested" / "empty.dat").write_bytes(b"")
            manifest = inspect_dataset_directory(root)
        self.assertEqual([entry["relative_path"] for entry in manifest["inventory"]],
                         ["nested/deeper/capture.bin", "nested/empty.dat", "root.CSV"])
        self.assertEqual(manifest["summary"]["files_by_extension"],
                         {".bin": 1, ".csv": 1, ".dat": 1})
        self.assertEqual(manifest["summary"]["empty_files"], 1)
        self.assertEqual(manifest["summary"]["unrecognized_files"], 2)
        self.assertTrue(all(item["supported_format"] is None for item in manifest["inventory"]))

    def test_relative_paths_are_stable_and_source_files_unchanged(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            file = root / "a" / "recording.raw"
            file.parent.mkdir()
            file.write_bytes(b"source data stays as-is")
            before = file.read_bytes()
            first = inspect_dataset_directory(root)
            second = inspect_dataset_directory(root)
            self.assertEqual(first["inventory"], second["inventory"])
            self.assertEqual(first["inventory"][0]["relative_path"], "a/recording.raw")
            self.assertEqual(file.read_bytes(), before)

    def test_manifest_serializes_and_uses_default_provenance(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "dataset"
            root.mkdir()
            manifest = inspect_dataset_directory(root, provenance={"license": "not_provided"})
            output = Path(temp) / "out" / "manifest.json"
            write_dataset_manifest(manifest, output)
            loaded = json.loads(output.read_text(encoding="utf-8"))
        self.assertEqual(loaded["manifest_schema_version"], "1.0")
        self.assertEqual(loaded["dataset"]["provenance"]["dataset_source"], "unknown")
        self.assertEqual(loaded["dataset"]["provenance"]["access_permission_status"], "not_provided")
        self.assertIn("T", loaded["inspection_timestamp"])
        self.assertTrue(loaded["inspection_timestamp"].endswith("Z"))

    def test_manifest_does_not_include_absolute_dataset_root(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "private" / "dataset"
            root.mkdir(parents=True)
            (root / "data.bin").write_bytes(b"x")
            manifest = inspect_dataset_directory(root)
            serialized = json.dumps(manifest)
        self.assertNotIn(str(root), serialized)
        self.assertNotIn(str(root.parent), serialized)

    def test_unreadable_file_is_reported_without_exposing_os_path(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            target = root / "blocked.bin"
            target.write_bytes(b"payload")
            original_open = Path.open

            def deny_target(path, *args, **kwargs):
                if path.name == "blocked.bin":
                    raise PermissionError(13, "permission denied", str(path))
                return original_open(path, *args, **kwargs)

            with patch.object(Path, "open", deny_target):
                manifest = inspect_dataset_directory(root)
        entry = manifest["inventory"][0]
        self.assertEqual(entry["inspection_status"], "unreadable")
        self.assertEqual(entry["relative_path"], "blocked.bin")
        self.assertNotIn(temp, json.dumps(manifest))

    def test_unreadable_directory_walk_errors_are_recorded(self):
        with tempfile.TemporaryDirectory() as temp:
            def fail_walk(root, topdown=True, onerror=None, followlinks=False):
                onerror(PermissionError(13, "permission denied", str(root)))
                return iter(())

            with patch("wifisense.data.inspection.os.walk", fail_walk):
                manifest = inspect_dataset_directory(temp)
        self.assertEqual(manifest["errors"][0]["path"], ".")
        self.assertIn("PermissionError", manifest["errors"][0]["detail"])
        self.assertNotIn(temp, json.dumps(manifest))

    def test_loaded_valid_and_invalid_recordings_are_reported(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "valid.fixture").write_text("synthetic", encoding="utf-8")
            (root / "invalid.fixture").write_text("synthetic", encoding="utf-8")
            valid = make_synthetic_recording(packet_count=3, rx_count=1, tx_count=1,
                                             subcarrier_count=1, recording_id="valid")
            bad_times = CSIRecording(valid.csi, [0.0, 0.1, 0.1], valid.metadata)
            report = validate_loaded_recording(bad_times)
            manifest = inspect_dataset_directory(
                root, loaded_recordings={"valid.fixture": valid, "invalid.fixture": bad_times}
            )
        self.assertTrue(validate_loaded_recording(valid)["valid"])
        self.assertFalse(report["valid"])
        self.assertFalse(report["checks"]["duplicate_timestamps"])
        self.assertEqual(manifest["validation_summary"], {
            "recordings_checked": 2, "valid_recordings": 1, "invalid_recordings": 1,
        })
        statuses = {entry["relative_path"]: entry["inspection_status"] for entry in manifest["inventory"]}
        self.assertEqual(statuses["valid.fixture"], "loaded_valid")
        self.assertEqual(statuses["invalid.fixture"], "loaded_invalid")

    def test_invalid_root_and_provenance_fields_fail_clearly(self):
        with tempfile.TemporaryDirectory() as temp:
            missing = Path(temp) / "missing"
            with self.assertRaisesRegex(DatasetInspectionError, "does not exist"):
                inspect_dataset_directory(missing)
            root = Path(temp) / "root"
            root.mkdir()
            with self.assertRaisesRegex(DatasetInspectionError, "unsupported provenance"):
                inspect_dataset_directory(root, provenance={"guessed_labels": "walking"})
            with self.assertRaisesRegex(DatasetInspectionError, "absolute local path"):
                inspect_dataset_directory(root, provenance={"dataset_source": str(root.resolve())})


if __name__ == "__main__":
    unittest.main()
