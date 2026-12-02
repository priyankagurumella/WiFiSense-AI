"""NumPy-backed CSI signal operations with list-compatible outputs.

Canonical recordings use [packet, rx, tx, subcarrier, component], where the
last axis stores [real, imaginary]. Derived signals omit that component axis
and retain packets first. Inputs are validated and copied into NumPy arrays;
caller-owned recordings and arrays are never modified. Results remain nested
lists to preserve the existing public behavior.
"""

from __future__ import annotations

import math
from typing import Any

import numpy as np

from wifisense.data.csi import CSIRecording, RecordingValidationError, validate_recording


class SignalProcessingError(ValueError):
    """Raised when a signal-processing input or parameter is invalid."""


def _as_real_array(value: Any, *, minimum_dimensions: int = 1, name: str = "signal") -> np.ndarray:
    """Validate a nested-list/NumPy input and return an independent float64 array."""
    try:
        array = np.asarray(value)
    except (TypeError, ValueError) as exc:
        raise SignalProcessingError(f"{name} must be a rectangular numeric array; ragged input is invalid") from exc
    if array.ndim < minimum_dimensions:
        raise SignalProcessingError(
            f"{name} must have at least {minimum_dimensions} dimensions; received {array.ndim}"
        )
    if array.size == 0 or any(dimension == 0 for dimension in array.shape):
        raise SignalProcessingError(f"{name} must have non-empty packet and feature dimensions")
    if np.issubdtype(array.dtype, np.bool_) or np.issubdtype(array.dtype, np.complexfloating):
        raise SignalProcessingError(f"{name} values must be real numeric values")
    if not np.issubdtype(array.dtype, np.number):
        raise SignalProcessingError(f"{name} values must be real numeric values")
    try:
        with np.errstate(over="ignore", invalid="ignore"):
            result = np.array(array, dtype=np.float64, copy=True)
    except (TypeError, ValueError, OverflowError) as exc:
        raise SignalProcessingError(f"{name} values cannot be represented as float64") from exc
    if not np.isfinite(result).all():
        raise SignalProcessingError(f"{name} contains missing or non-finite values")
    return result


def _finite_result(array: np.ndarray, description: str) -> np.ndarray:
    if not np.isfinite(array).all():
        raise SignalProcessingError(f"{description} is outside the finite numeric range")
    return array


def _recording_array(recording: CSIRecording) -> np.ndarray:
    try:
        validate_recording(recording)
    except RecordingValidationError as exc:
        raise SignalProcessingError(f"invalid CSI recording: {exc}") from exc
    if recording.metadata["component_representation"] != "real_imag":
        raise SignalProcessingError(
            "signal extraction requires real/imaginary component pairs; convert the source "
            "recording in its dataset adapter"
        )
    return _as_real_array(recording.csi, minimum_dimensions=5, name="CSI recording")


def extract_amplitude(recording: CSIRecording) -> Any:
    """Return sqrt(real² + imaginary²) as [packet, rx, tx, subcarrier]."""
    csi = _recording_array(recording)
    with np.errstate(over="ignore", invalid="ignore"):
        amplitude = np.hypot(csi[..., 0], csi[..., 1])
    return _finite_result(amplitude, "amplitude extraction").tolist()


def extract_phase(recording: CSIRecording) -> Any:
    """Return phase in radians using atan2(imaginary, real)."""
    csi = _recording_array(recording)
    phase = np.arctan2(csi[..., 1], csi[..., 0])
    return _finite_result(phase, "phase extraction").tolist()


def unwrap_phase(phase: Any) -> Any:
    """Unwrap each phase trace along the packet axis (axis 0)."""
    values = _as_real_array(phase, name="phase")
    with np.errstate(over="ignore", invalid="ignore"):
        unwrapped = np.unwrap(values, axis=0)
    return _finite_result(unwrapped, "phase unwrapping").tolist()


def normalize_signal(signal: Any, method: str = "zscore") -> Any:
    """Z-score each packet-axis feature trace; constant traces become zeros.

    Uses population standard deviation. Values are scaled before calculating
    moments to reduce overflow for large but finite inputs.
    """
    if method != "zscore":
        raise SignalProcessingError("method must be 'zscore'")
    values = _as_real_array(signal, name="signal")
    scale = np.max(np.abs(values), axis=0, keepdims=True)
    scaled = np.divide(values, scale, out=np.zeros_like(values), where=scale != 0)
    mean = np.mean(scaled, axis=0, keepdims=True)
    variance = np.mean(np.square(scaled - mean), axis=0, keepdims=True)
    deviation = np.sqrt(variance)
    normalized = np.divide(
        scaled - mean, deviation, out=np.zeros_like(scaled), where=deviation != 0
    )
    return _finite_result(normalized, "z-score normalization").tolist()


def _safe_mean_axis0(values: np.ndarray) -> np.ndarray:
    """Compute a feature-wise mean after scaling to avoid summation overflow."""
    scale = np.max(np.abs(values), axis=0)
    scaled = np.divide(values, scale, out=np.zeros_like(values), where=scale != 0)
    mean = np.mean(scaled, axis=0) * scale
    return _finite_result(mean, "moving-average result")


def smooth_moving_average(signal: Any, window_size: int = 3) -> Any:
    """Centered moving average over packets; edges use available samples.

    For even windows, the extra sample is taken from the right. This simple
    smoother does not claim to remove all real-world CSI noise.
    """
    if isinstance(window_size, bool) or not isinstance(window_size, int) or window_size <= 0:
        raise SignalProcessingError("window_size must be a positive integer")
    values = _as_real_array(signal, name="signal")
    packet_count = values.shape[0]
    left = (window_size - 1) // 2
    right = window_size // 2
    smoothed = np.stack([
        _safe_mean_axis0(values[max(0, index - left):min(packet_count, index + right + 1)])
        for index in range(packet_count)
    ], axis=0)
    return _finite_result(smoothed, "moving-average result").tolist()


def extract_features(signal: Any) -> dict[str, Any]:
    """Return packet-axis mean, population stddev, min, max, and variance."""
    values = _as_real_array(signal, name="signal")
    scale = np.max(np.abs(values), axis=0)
    scaled = np.divide(values, scale, out=np.zeros_like(values), where=scale != 0)
    mean_scaled = np.mean(scaled, axis=0)
    variance_scaled = np.mean(np.square(scaled - mean_scaled), axis=0)
    mean = mean_scaled * scale
    deviation = np.sqrt(variance_scaled) * scale
    with np.errstate(over="ignore", invalid="ignore"):
        variance = variance_scaled * scale * scale
    if not np.isfinite(mean).all() or not np.isfinite(deviation).all() or not np.isfinite(variance).all():
        raise SignalProcessingError("statistics are outside the finite numeric range")
    return {
        "mean": mean.tolist(),
        "standard_deviation": deviation.tolist(),
        "minimum": np.min(values, axis=0).tolist(),
        "maximum": np.max(values, axis=0).tolist(),
        "variance": variance.tolist(),
    }
