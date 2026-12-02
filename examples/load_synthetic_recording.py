"""Generate and load a software-only synthetic CSI recording."""

from wifisense.data import load_recording
from wifisense.data.synthetic import make_synthetic_recording


def main() -> None:
    generated = make_synthetic_recording(recording_id="example-recording-001")
    loaded = load_recording(generated)
    print("Synthetic software fixture only; not a real Wi-Fi measurement.")
    print(f"recording_id: {loaded.metadata['recording_id']}")
    print(f"source_key: {loaded.metadata['source_key']}")
    print(f"packet_count: {len(loaded.timestamps)}")
    print("canonical_shape: [packet, rx, tx, subcarrier, component]")
    print(f"shape: [{len(loaded.csi)}, 2, 1, 3, 2]")


if __name__ == "__main__":
    main()
