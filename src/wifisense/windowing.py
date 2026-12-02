"""Fixed-packet windowing for canonical CSI recordings.

Windowing is data preparation only. It does not inspect labels, infer tasks,
or perform recognition. Each output keeps the source recording ID and records
its source packet bounds in metadata.
"""

from __future__ import annotations

from copy import deepcopy
from dataclasses import replace
from typing import Literal

import numpy as np

from wifisense.data.csi import CSIRecording, RecordingValidationError, validate_recording


IncompleteWindowPolicy = Literal["drop", "error"]


class WindowingError(ValueError):
    """Raised for invalid window configuration or unsuitable recordings."""


def window_recording(
    recording: CSIRecording,
    window_length: int,
    stride: int,
    incomplete_policy: IncompleteWindowPolicy,
) -> list[CSIRecording]:
    """Split a validated recording into fixed-length packet windows.

    ``window_length`` and ``stride`` are packet counts. Stride smaller than,
    equal to, or greater than window length produces overlap, adjacency, or
    gaps respectively. ``incomplete_policy`` is ``"drop"`` to discard the
    final partial candidate or ``"error"`` to reject it. A recording that
    cannot produce any complete window always raises instead of returning an
    ambiguous empty result.

    CSI arrays are copied per window (NumPy arrays remain ndarrays; nested
    sequences remain lists). Timestamp slices are also independent. The
    original recording, metadata, and arrays are never modified. Annotations
    are carried through unchanged because their schema is dataset-specific and
    this generic utility must not guess how to clip label intervals.
    """
    if isinstance(window_length, bool) or not isinstance(window_length, int) or window_length <= 0:
        raise WindowingError("window_length must be a positive integer packet count")
    if isinstance(stride, bool) or not isinstance(stride, int) or stride <= 0:
        raise WindowingError("stride must be a positive integer packet count")
    if incomplete_policy not in ("drop", "error"):
        raise WindowingError("incomplete_policy must be 'drop' or 'error'")
    try:
        validate_recording(recording)
    except RecordingValidationError as exc:
        raise WindowingError(f"invalid CSI recording: {exc}") from exc

    packet_count = len(recording.timestamps)
    starts = list(range(0, packet_count - window_length + 1, stride))
    next_start = starts[-1] + stride if starts else 0
    has_incomplete_candidate = next_start < packet_count
    if has_incomplete_candidate and incomplete_policy == "error":
        available = packet_count - next_start
        raise WindowingError(
            f"incomplete final window at packet {next_start}: needs {window_length} packets, "
            f"only {available} remain"
        )
    if not starts:
        raise WindowingError(
            f"recording has {packet_count} packets; no complete window of {window_length} packets can be produced"
        )

    windows: list[CSIRecording] = []
    for window_index, start in enumerate(starts):
        end_exclusive = start + window_length
        end_inclusive = end_exclusive - 1
        csi_slice = recording.csi[start:end_exclusive]
        if isinstance(recording.csi, np.ndarray):
            window_csi = csi_slice.copy()
        else:
            window_csi = deepcopy(csi_slice)
        timestamp_slice = recording.timestamps[start:end_exclusive]
        if isinstance(timestamp_slice, np.ndarray):
            window_timestamps = timestamp_slice.copy()
        else:
            window_timestamps = list(timestamp_slice)

        metadata = dict(recording.metadata)
        metadata["window"] = {
            "window_index": window_index,
            "start_packet_index": start,
            "end_packet_index": end_inclusive,
            "end_packet_index_exclusive": end_exclusive,
        }
        windows.append(replace(
            recording,
            csi=window_csi,
            timestamps=window_timestamps,
            metadata=metadata,
        ))
    return windows
