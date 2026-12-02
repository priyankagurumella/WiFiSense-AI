import copy
import importlib.util
import math
import unittest

from wifisense.data.synthetic import make_synthetic_recording
from wifisense.signal import (
    SignalProcessingError,
    extract_amplitude,
    extract_features,
    extract_phase,
    normalize_signal,
    smooth_moving_average,
    unwrap_phase,
)


class SignalProcessingTests(unittest.TestCase):
    def setUp(self):
        self.recording = make_synthetic_recording(packet_count=4, rx_count=1, tx_count=1,
                                                 subcarrier_count=1)

    def test_amplitude_and_phase_are_numerically_correct(self):
        amplitude = extract_amplitude(self.recording)
        phase = extract_phase(self.recording)
        self.assertAlmostEqual(amplitude[1][0][0][0], math.sqrt(2.0))
        self.assertAlmostEqual(phase[1][0][0][0], -math.pi / 4.0)
        self.assertEqual(len(amplitude), 4)

    def test_unwrap_corrects_packet_axis_wrap(self):
        wrapped = [[[[3.0]]], [[[-3.0]]], [[[-2.8]]]]
        result = unwrap_phase(wrapped)
        self.assertAlmostEqual(result[0][0][0][0], 3.0)
        self.assertAlmostEqual(result[1][0][0][0], -3.0 + 2 * math.pi)
        self.assertAlmostEqual(result[2][0][0][0], -2.8 + 2 * math.pi)

    def test_unwrap_negative_wrap_boundary_and_single_packet(self):
        negative = unwrap_phase([[[[-3.0]]], [[[3.0]]]])
        self.assertAlmostEqual(negative[1][0][0][0], 3.0 - 2 * math.pi)
        boundary = unwrap_phase([[[[0.0]]], [[[math.pi]]], [[[0.0]]]])
        self.assertEqual(boundary, [[[[0.0]]], [[[math.pi]]], [[[0.0]]]])
        one_packet = [[[[1.25]]]]
        self.assertEqual(unwrap_phase(one_packet), one_packet)

    def test_packet_transforms_keep_multiple_feature_traces_independent(self):
        signal = [[[[1.0, 10.0]]], [[[3.0, 10.0]]], [[[5.0, 10.0]]]]
        normalized = normalize_signal(signal)
        self.assertAlmostEqual(normalized[0][0][0][0], -math.sqrt(1.5))
        self.assertEqual([packet[0][0][1] for packet in normalized], [0.0, 0.0, 0.0])
        self.assertEqual([packet[0][0][1] for packet in smooth_moving_average(signal)],
                         [10.0, 10.0, 10.0])

    def test_single_packet_and_even_or_oversized_smoothing_windows(self):
        single = [[[[8.0]]]]
        self.assertEqual(normalize_signal(single), [[[[0.0]]]])
        self.assertEqual(smooth_moving_average(single, 8), single)
        signal = [[[[1.0]]], [[[2.0]]], [[[3.0]]], [[[4.0]]]]
        even = smooth_moving_average(signal, 2)
        self.assertEqual([packet[0][0][0] for packet in even], [1.5, 2.5, 3.5, 4.0])
        oversized = smooth_moving_average(signal, 9)
        self.assertEqual([packet[0][0][0] for packet in oversized], [2.5, 2.5, 2.5, 2.5])

    def test_empty_and_invalid_inputs_raise_clear_errors(self):
        for function in (normalize_signal, unwrap_phase, extract_features, smooth_moving_average):
            with self.subTest(function=function.__name__), self.assertRaisesRegex(
                SignalProcessingError, "non-empty"
            ):
                function([])
        with self.assertRaisesRegex(SignalProcessingError, "real numeric"):
            extract_features([[[[1 + 2j]]]])

    def test_real_signal_functions_accept_integers_and_floats(self):
        signal = [[[[1]]], [[[2.5]]], [[[4]]]]
        normalized = normalize_signal(signal)
        smoothed = smooth_moving_average(signal, window_size=2)
        features = extract_features(signal)
        self.assertAlmostEqual(normalized[0][0][0][0], -1.224744871391589)
        self.assertEqual([packet[0][0][0] for packet in smoothed], [1.75, 3.25, 4.0])
        self.assertAlmostEqual(features["mean"][0][0][0], 2.5)
        self.assertEqual(features["minimum"][0][0][0], 1.0)
        self.assertEqual(features["maximum"][0][0][0], 4.0)

    def test_real_signal_functions_reject_complex_and_boolean_values(self):
        for invalid in (1 + 0j, True):
            with self.subTest(value=invalid), self.assertRaisesRegex(
                SignalProcessingError, "real numeric"
            ):
                extract_features([[[[invalid]]]])

    def test_extreme_finite_values_are_handled_or_reported(self):
        maximum = float.fromhex("0x1.fffffffffffffp+1023")
        signal = [[[[maximum]]], [[[maximum]]]]
        self.assertEqual(normalize_signal(signal), [[[[0.0]]], [[[0.0]]]])
        self.assertEqual(smooth_moving_average(signal, 2), signal)
        features = extract_features(signal)
        self.assertEqual(features["mean"][0][0][0], maximum)
        self.assertEqual(features["variance"][0][0][0], 0.0)
        opposite = [[[[maximum]]], [[[ -maximum ]]]]
        with self.assertRaisesRegex(SignalProcessingError, "finite numeric range"):
            extract_features(opposite)

    @unittest.skipUnless(importlib.util.find_spec("numpy"), "NumPy is not installed")
    def test_numpy_derived_arrays_are_accepted(self):
        import numpy as np

        signal = np.asarray([[[[1.0]]], [[[3.0]]], [[[5.0]]]], dtype=np.float64)
        self.assertAlmostEqual(normalize_signal(signal)[0][0][0][0], -math.sqrt(1.5))
        self.assertAlmostEqual(extract_features(signal)["mean"][0][0][0], 3.0)

    def test_numpy_and_nested_list_results_match_for_all_operations(self):
        import numpy as np

        recording_array = np.asarray(self.recording.csi, dtype=np.float64)
        array_recording = type(self.recording)(
            csi=recording_array,
            timestamps=np.asarray(self.recording.timestamps, dtype=np.float64),
            metadata=self.recording.metadata,
            annotations=self.recording.annotations,
        )
        original = recording_array.copy()
        self.assertEqual(extract_amplitude(array_recording), extract_amplitude(self.recording))
        self.assertEqual(extract_phase(array_recording), extract_phase(self.recording))
        np.testing.assert_array_equal(recording_array, original)

        list_signal = extract_amplitude(self.recording)
        array_signal = np.asarray(list_signal, dtype=np.float64)
        self.assertEqual(unwrap_phase(array_signal), unwrap_phase(list_signal))
        self.assertEqual(normalize_signal(array_signal), normalize_signal(list_signal))
        self.assertEqual(smooth_moving_average(array_signal, 2), smooth_moving_average(list_signal, 2))
        self.assertEqual(extract_features(array_signal), extract_features(list_signal))
        np.testing.assert_array_equal(array_signal, np.asarray(list_signal))

    def test_numpy_constant_single_packet_and_oversized_window_edges(self):
        import numpy as np

        constant = np.full((1, 2, 1), 7.0)
        self.assertEqual(normalize_signal(constant), [[[0.0], [0.0]]])
        self.assertEqual(smooth_moving_average(constant, window_size=9), constant.tolist())
        self.assertEqual(unwrap_phase(np.asarray([[[2.0]]])), [[[2.0]]])

    def test_numpy_nonfinite_complex_and_empty_inputs_are_rejected(self):
        import numpy as np

        with self.assertRaisesRegex(SignalProcessingError, "non-empty"):
            normalize_signal(np.empty((0, 1)))
        with self.assertRaisesRegex(SignalProcessingError, "non-finite"):
            extract_features(np.asarray([[[float("nan")]]]))
        with self.assertRaisesRegex(SignalProcessingError, "real numeric"):
            smooth_moving_average(np.asarray([[[1.0 + 0.0j]]]))

    def test_zscore_normalization_and_constant_signal(self):
        signal = [[[[1.0]]], [[[2.0]]], [[[3.0]]]]
        normalized = normalize_signal(signal)
        self.assertAlmostEqual(normalized[0][0][0][0], -math.sqrt(1.5))
        self.assertAlmostEqual(normalized[2][0][0][0], math.sqrt(1.5))
        self.assertEqual(normalize_signal([[[[7.0]]], [[[7.0]]]]) ,
                         [[[[0.0]]], [[[0.0]]]])

    def test_moving_average_and_edge_behavior(self):
        signal = [[[[1.0]]], [[[2.0]]], [[[3.0]]], [[[4.0]]]]
        smoothed = smooth_moving_average(signal, window_size=3)
        self.assertEqual([packet[0][0][0] for packet in smoothed], [1.5, 2.0, 3.0, 3.5])
        self.assertEqual(smooth_moving_average(signal, window_size=1), signal)

    def test_features_are_calculated_over_packet_axis(self):
        signal = [[[[1.0]]], [[[2.0]]], [[[3.0]]]]
        features = extract_features(signal)
        self.assertEqual(features["mean"][0][0][0], 2.0)
        self.assertAlmostEqual(features["standard_deviation"][0][0][0], math.sqrt(2 / 3))
        self.assertEqual(features["minimum"][0][0][0], 1.0)
        self.assertEqual(features["maximum"][0][0][0], 3.0)
        self.assertAlmostEqual(features["variance"][0][0][0], 2 / 3)

    def test_recording_and_input_arrays_are_not_modified(self):
        original = copy.deepcopy(self.recording.csi)
        extract_amplitude(self.recording)
        extract_phase(self.recording)
        self.assertEqual(self.recording.csi, original)
        signal = [[[[1.0]]], [[[2.0]]]]
        before = copy.deepcopy(signal)
        smooth_moving_average(signal)
        normalize_signal(signal)
        self.assertEqual(signal, before)

    def test_invalid_signal_values_and_shapes_are_rejected(self):
        with self.assertRaisesRegex(SignalProcessingError, "ragged"):
            smooth_moving_average([[[[1.0]]], [[[2.0], [3.0]]]])
        with self.assertRaisesRegex(SignalProcessingError, "non-finite"):
            extract_features([[[[float("nan")]]]])
        with self.assertRaisesRegex(SignalProcessingError, "numeric"):
            normalize_signal([[[[True]]]])

    def test_invalid_configurations_are_rejected(self):
        signal = [[[[1.0]]], [[[2.0]]]]
        for bad_size in (0, -1, 1.5, True):
            with self.subTest(window_size=bad_size), self.assertRaisesRegex(
                SignalProcessingError, "positive integer"
            ):
                smooth_moving_average(signal, window_size=bad_size)
        with self.assertRaisesRegex(SignalProcessingError, "method must be 'zscore'"):
            normalize_signal(signal, method="minmax")

    def test_complex_recording_requires_explicit_real_imag_adapter_conversion(self):
        complex_recording = make_synthetic_recording(component_representation="complex")
        with self.assertRaisesRegex(SignalProcessingError, "requires real/imaginary"):
            extract_amplitude(complex_recording)


if __name__ == "__main__":
    unittest.main()
