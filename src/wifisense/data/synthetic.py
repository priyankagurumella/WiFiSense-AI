"""Small deterministic synthetic CSI recordings for software tests only."""

from .csi import CSIRecording, load_recording


def make_synthetic_recording(
    *, packet_count: int = 4, rx_count: int = 2, tx_count: int = 1,
    subcarrier_count: int = 3, component_representation: str = "real_imag",
    recording_id: str = "synthetic-recording-001",
) -> CSIRecording:
    """Create a tiny deterministic fixture; values are not real Wi-Fi measurements."""
    if component_representation not in ("complex", "real_imag"):
        raise ValueError("component_representation must be 'complex' or 'real_imag'")
    csi = []
    for packet in range(packet_count):
        packet_values = []
        for rx in range(rx_count):
            rx_values = []
            for tx in range(tx_count):
                tx_values = []
                for sc in range(subcarrier_count):
                    if component_representation == "complex":
                        tx_values.append([complex(packet + rx + tx + sc, 0.25 * (packet + sc))])
                    else:
                        tx_values.append([float(packet + rx + tx + sc), float(-packet - sc)])
                rx_values.append(tx_values)
            packet_values.append(rx_values)
        csi.append(packet_values)
    recording = CSIRecording(
        csi=csi,
        timestamps=[index * 0.05 for index in range(packet_count)],
        metadata={
            "dataset_id": "synthetic-test-only", "dataset_version": "1",
            "recording_id": recording_id, "source_key": f"synthetic/{recording_id}",
            "timestamp_clock": "seconds_from_recording_start",
            "component_representation": component_representation,
            "participant_id": "synthetic-participant-001", "session_id": "synthetic-session-001",
        },
    )
    return load_recording(recording)
