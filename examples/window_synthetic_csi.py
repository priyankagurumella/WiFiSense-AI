"""Demonstrate packet windowing on synthetic software-test data only."""

from wifisense.data.synthetic import make_synthetic_recording
from wifisense.windowing import window_recording


def main() -> None:
    recording = make_synthetic_recording(packet_count=10, recording_id="window-example-001")
    windows = window_recording(recording, window_length=4, stride=3, incomplete_policy="drop")
    print("Synthetic fixture only; not a real Wi-Fi measurement.")
    print("Windowing prepares packet segments; it does not recognize human activities.")
    for window in windows:
        bounds = window.metadata["window"]
        print(
            f"window {bounds['window_index']}: packets "
            f"{bounds['start_packet_index']}..{bounds['end_packet_index']} inclusive; "
            f"timestamps {window.timestamps[0]:.2f}..{window.timestamps[-1]:.2f} s"
        )


if __name__ == "__main__":
    main()
