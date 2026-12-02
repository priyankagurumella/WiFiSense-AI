import copy
import math
import unittest
import importlib.util

from wifisense.data import CSIRecording, RecordingValidationError, load_recording
from wifisense.data.synthetic import make_synthetic_recording


class CSIRecordingLoaderTests(unittest.TestCase):
    def recording_with(self, csi, representation="real_imag", timestamps=None):
        base = make_synthetic_recording(packet_count=len(csi))
        metadata = dict(base.metadata, component_representation=representation)
        return CSIRecording(csi=csi, timestamps=base.timestamps if timestamps is None else timestamps,
                            metadata=metadata)

    def test_valid_recording_preserves_id_and_metadata(self):
        recording = make_synthetic_recording(recording_id="preserve-me")
        loaded = load_recording(recording)
        self.assertIs(loaded, recording)
        self.assertEqual(loaded.metadata["recording_id"], "preserve-me")
        self.assertEqual(loaded.metadata["participant_id"], "synthetic-participant-001")
        self.assertEqual(len(loaded.csi), len(loaded.timestamps))

    def test_invalid_dimensions_are_rejected(self):
        recording = make_synthetic_recording()
        invalid = CSIRecording(csi=recording.csi[0], timestamps=recording.timestamps,
                               metadata=recording.metadata)
        with self.assertRaisesRegex(RecordingValidationError, "5 dimensions"):
            load_recording(invalid)

    def test_ragged_arrays_are_rejected(self):
        recording = make_synthetic_recording()
        csi = copy.deepcopy(recording.csi)
        csi[0][0].pop()
        invalid = CSIRecording(csi=csi, timestamps=recording.timestamps,
                               metadata=recording.metadata)
        with self.assertRaisesRegex(RecordingValidationError, "ragged"):
            load_recording(invalid)

    def test_missing_values_are_rejected(self):
        recording = make_synthetic_recording()
        csi = copy.deepcopy(recording.csi)
        csi[0][0][0][0][0] = None
        invalid = CSIRecording(csi=csi, timestamps=recording.timestamps,
                               metadata=recording.metadata)
        with self.assertRaisesRegex(RecordingValidationError, "missing value"):
            load_recording(invalid)

    def test_non_finite_values_are_rejected(self):
        recording = make_synthetic_recording()
        csi = copy.deepcopy(recording.csi)
        csi[0][0][0][0][0] = math.inf
        invalid = CSIRecording(csi=csi, timestamps=recording.timestamps,
                               metadata=recording.metadata)
        with self.assertRaisesRegex(RecordingValidationError, "non-finite"):
            load_recording(invalid)

    def test_missing_required_metadata_is_rejected(self):
        recording = make_synthetic_recording()
        metadata = dict(recording.metadata)
        del metadata["recording_id"]
        invalid = CSIRecording(csi=recording.csi, timestamps=recording.timestamps,
                               metadata=metadata)
        with self.assertRaisesRegex(RecordingValidationError, "metadata.recording_id is required"):
            load_recording(invalid)

    def test_timestamp_count_must_match_packet_count(self):
        recording = make_synthetic_recording()
        invalid = CSIRecording(csi=recording.csi, timestamps=recording.timestamps[:-1],
                               metadata=recording.metadata)
        with self.assertRaisesRegex(RecordingValidationError, "timestamp count"):
            load_recording(invalid)

    def test_timestamps_must_be_finite_and_strictly_increasing(self):
        recording = make_synthetic_recording()
        for timestamps, message in (([0.0, 0.05, 0.05, 0.15], "strictly increasing"),
                                    ([0.0, math.nan, 0.1, 0.15], "non-finite")):
            invalid = CSIRecording(csi=recording.csi, timestamps=timestamps,
                                   metadata=recording.metadata)
            with self.subTest(timestamps=timestamps), self.assertRaisesRegex(
                RecordingValidationError, message
            ):
                load_recording(invalid)

    def test_real_imag_rejects_complex_boolean_missing_and_nonfinite_components(self):
        for value, message in ((1 + 2j, "must be a real numeric value"),
                               (True, "non-numeric"), (None, "missing value"),
                               (float("inf"), "non-finite")):
            csi = [[[[[value, 0.0]]]]]
            with self.subTest(value=value), self.assertRaisesRegex(RecordingValidationError, message):
                load_recording(self.recording_with(csi, timestamps=[0.0]))

    def test_real_imag_accepts_ordinary_integer_and_float_components(self):
        csi = [[[[[1, -2.5]]]]]
        recording = self.recording_with(csi, timestamps=[0.0])
        self.assertIs(load_recording(recording), recording)

    def test_complex_representation_requires_complex_components(self):
        metadata = dict(make_synthetic_recording(component_representation="complex").metadata)
        recording = CSIRecording(csi=[[[[[1.0]]]]], timestamps=[0.0], metadata=metadata)
        with self.assertRaisesRegex(RecordingValidationError, "must be a complex value"):
            load_recording(recording)

    def test_complex_representation_rejects_boolean_and_nonfinite_complex_values(self):
        metadata = dict(make_synthetic_recording(component_representation="complex").metadata)
        for value, message in ((True, "non-numeric"), (complex(float("nan"), 1), "non-finite")):
            recording = CSIRecording(csi=[[[[[value]]]]], timestamps=[0.0], metadata=metadata)
            with self.subTest(value=value), self.assertRaisesRegex(RecordingValidationError, message):
                load_recording(recording)

    def test_complex_representation_accepts_finite_complex_components(self):
        recording = make_synthetic_recording(packet_count=1, rx_count=1, tx_count=1,
                                             subcarrier_count=1, component_representation="complex")
        self.assertIs(load_recording(recording), recording)

    @unittest.skipUnless(importlib.util.find_spec("numpy"), "NumPy is not installed")
    def test_numpy_arrays_and_scalar_types_are_supported(self):
        import numpy as np

        base = make_synthetic_recording(packet_count=2, rx_count=1, tx_count=1, subcarrier_count=1)
        csi = np.asarray(base.csi, dtype=np.float64)
        timestamps = np.asarray([0.0, 0.05], dtype=np.float64)
        recording = CSIRecording(csi=csi, timestamps=timestamps, metadata=base.metadata)
        self.assertIs(load_recording(recording), recording)

        complex_base = make_synthetic_recording(packet_count=1, rx_count=1, tx_count=1,
                                                subcarrier_count=1, component_representation="complex")
        complex_csi = np.asarray(complex_base.csi, dtype=np.complex128)
        loaded = load_recording(CSIRecording(complex_csi, np.asarray([0.0]), complex_base.metadata))
        self.assertEqual(loaded.metadata["recording_id"], complex_base.metadata["recording_id"])


if __name__ == "__main__":
    unittest.main()
