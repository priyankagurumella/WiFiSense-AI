import copy
import unittest
from dataclasses import replace

import numpy as np

from wifisense.data import CSIRecording
from wifisense.data.synthetic import make_synthetic_recording
from wifisense.windowing import WindowingError, window_recording


class CSIWindowingTests(unittest.TestCase):
    def make_recording(self, packet_count=10, as_numpy=False):
        recording = make_synthetic_recording(packet_count=packet_count, rx_count=1,
                                             tx_count=1, subcarrier_count=1,
                                             recording_id="window-source")
        if not as_numpy:
            return recording
        return CSIRecording(
            csi=np.asarray(recording.csi, dtype=np.float64),
            timestamps=np.asarray(recording.timestamps, dtype=np.float64),
            metadata=recording.metadata,
            annotations=recording.annotations,
        )

    def test_overlapping_windows_and_bounds(self):
        recording = self.make_recording()
        windows = window_recording(recording, 4, 2, "drop")
        self.assertEqual(len(windows), 4)
        self.assertEqual([window.metadata["window"]["start_packet_index"] for window in windows],
                         [0, 2, 4, 6])
        self.assertEqual([window.metadata["window"]["end_packet_index"] for window in windows],
                         [3, 5, 7, 9])

    def test_non_overlapping_and_gapped_windows(self):
        recording = self.make_recording(packet_count=12)
        adjacent = window_recording(recording, 3, 3, "drop")
        gapped = window_recording(recording, 3, 5, "drop")
        self.assertEqual([w.metadata["window"]["start_packet_index"] for w in adjacent], [0, 3, 6, 9])
        self.assertEqual([w.metadata["window"]["start_packet_index"] for w in gapped], [0, 5])

    def test_exact_fit_and_short_recording(self):
        exact = self.make_recording(packet_count=4)
        windows = window_recording(exact, 4, 4, "error")
        self.assertEqual(len(windows), 1)
        self.assertEqual(windows[0].timestamps, exact.timestamps)
        with self.assertRaisesRegex(WindowingError, "no complete window"):
            window_recording(self.make_recording(packet_count=3), 4, 1, "drop")

    def test_incomplete_final_window_drop_and_error_policies(self):
        recording = self.make_recording(packet_count=10)
        dropped = window_recording(recording, 4, 3, "drop")
        self.assertEqual([w.metadata["window"]["start_packet_index"] for w in dropped], [0, 3, 6])
        with self.assertRaisesRegex(WindowingError, "incomplete final window"):
            window_recording(recording, 4, 3, "error")
        with self.assertRaisesRegex(WindowingError, "no complete window"):
            window_recording(self.make_recording(packet_count=2), 4, 1, "drop")
        with self.assertRaisesRegex(WindowingError, "incomplete final window"):
            window_recording(self.make_recording(packet_count=2), 4, 1, "error")

    def test_preserves_timestamps_identity_metadata_and_annotations(self):
        source = self.make_recording(packet_count=8)
        source = replace(source, annotations=({"dataset_label": "kept as supplied"},))
        original_metadata = copy.deepcopy(dict(source.metadata))
        window = window_recording(source, 3, 3, "drop")[1]
        self.assertEqual(window.metadata["recording_id"], "window-source")
        self.assertEqual(window.metadata["source_key"], source.metadata["source_key"])
        self.assertEqual(window.metadata["dataset_id"], source.metadata["dataset_id"])
        self.assertEqual(window.timestamps, source.timestamps[3:6])
        self.assertIs(window.annotations, source.annotations)
        self.assertEqual(dict(source.metadata), original_metadata)
        self.assertEqual(window.metadata["window"], {
            "window_index": 1,
            "start_packet_index": 3,
            "end_packet_index": 5,
            "end_packet_index_exclusive": 6,
        })

    def test_numpy_and_nested_list_windows_match_and_are_independent(self):
        list_recording = self.make_recording(packet_count=8)
        numpy_recording = self.make_recording(packet_count=8, as_numpy=True)
        list_windows = window_recording(list_recording, 3, 2, "drop")
        array_windows = window_recording(numpy_recording, 3, 2, "drop")
        self.assertEqual(len(list_windows), len(array_windows))
        for list_window, array_window in zip(list_windows, array_windows):
            self.assertEqual(list_window.timestamps, array_window.timestamps.tolist())
            self.assertEqual(list_window.csi, array_window.csi.tolist())
            self.assertEqual(list_window.metadata["window"], array_window.metadata["window"])
        array_windows[0].csi[0, 0, 0, 0, 0] = 999.0
        self.assertNotEqual(numpy_recording.csi[0, 0, 0, 0, 0], 999.0)
        list_windows[0].csi[0][0][0][0][0] = 999.0
        self.assertNotEqual(list_recording.csi[0][0][0][0][0], 999.0)

    def test_invalid_arguments_and_recording_timestamps(self):
        recording = self.make_recording()
        for length, stride, policy, message in (
            (0, 1, "drop", "window_length"),
            (2, 0, "drop", "stride"),
            (True, 1, "drop", "window_length"),
            (2, 1, "pad", "incomplete_policy"),
        ):
            with self.subTest(length=length, stride=stride, policy=policy), self.assertRaisesRegex(
                WindowingError, message
            ):
                window_recording(recording, length, stride, policy)
        invalid = CSIRecording(recording.csi, [0.0, 0.2, 0.1] + recording.timestamps[3:],
                               recording.metadata)
        with self.assertRaisesRegex(WindowingError, "timestamps must be strictly increasing"):
            window_recording(invalid, 2, 1, "drop")


if __name__ == "__main__":
    unittest.main()
