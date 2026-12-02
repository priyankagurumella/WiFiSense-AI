"""Demonstrate basic processing with synthetic software-test data only."""

from wifisense.data.synthetic import make_synthetic_recording
from wifisense.signal import (
    extract_amplitude,
    extract_features,
    extract_phase,
    smooth_moving_average,
    unwrap_phase,
)


def main() -> None:
    recording = make_synthetic_recording(recording_id="signal-example-001")
    amplitude = extract_amplitude(recording)
    phase = extract_phase(recording)
    unwrapped = unwrap_phase(phase)
    smoothed = smooth_moving_average(amplitude, window_size=3)
    features = extract_features(smoothed)
    print("Synthetic fixture only; these values are not real Wi-Fi measurements.")
    print(f"recording_id: {recording.metadata['recording_id']}")
    print(f"first amplitude: {amplitude[0][0][0][0]:.6f}")
    print(f"first phase (radians): {phase[0][0][0][0]:.6f}")
    print(f"first unwrapped phase (radians): {unwrapped[0][0][0][0]:.6f}")
    print(f"first smoothed amplitude: {smoothed[0][0][0][0]:.6f}")
    print(f"mean amplitude by rx/tx/subcarrier: {features['mean']}")


if __name__ == "__main__":
    main()
