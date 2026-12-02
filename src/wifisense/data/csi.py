"""Canonical CSI recording contract and validation (no signal processing)."""

from __future__ import annotations

from dataclasses import dataclass
import math
import numbers
from typing import Any, Mapping, Protocol, Sequence, runtime_checkable


@dataclass(frozen=True)
class CSIRecording:
    """One recording with CSI shaped [packet, rx, tx, subcarrier, component].

    ``csi`` may be a nested sequence or an array-like object (such as a NumPy
    ndarray). The component axis must be length 1 for complex values or length
    2 for explicit real/imaginary values. Timestamps are seconds relative to a
    documented recording clock; metadata must include ``timestamp_clock``.
    """

    csi: Any
    timestamps: Sequence[float]
    metadata: Mapping[str, Any]
    annotations: Sequence[Mapping[str, Any]] = ()


class RecordingValidationError(ValueError):
    """Raised when a canonical recording violates its data contract."""


@runtime_checkable
class DatasetAdapter(Protocol):
    """Source-specific adapter interface; implementations preserve source IDs."""

    def describe(self, source: Any) -> Mapping[str, Any]: ...

    def list_recordings(self, source: Any) -> Sequence[str]: ...

    def read_recording(self, source: Any, recording_key: str) -> CSIRecording: ...

    def validate(self, recording: CSIRecording) -> None: ...


def _shape(value: Any, path: str = "csi") -> tuple[int, ...]:
    """Return a rectangular array-like shape and reject ragged/non-array data."""
    if hasattr(value, "shape"):
        try:
            shape = tuple(int(dimension) for dimension in value.shape)
        except (TypeError, ValueError) as exc:
            raise RecordingValidationError("csi must expose a valid rectangular shape") from exc
        return shape
    value = _python_scalar(value)
    if value is None or isinstance(value, numbers.Number):
        return ()

    if isinstance(value, (str, bytes, bytearray)) or not hasattr(value, "__len__") or not hasattr(value, "__getitem__"):
        raise RecordingValidationError(f"{path} must be a five-dimensional rectangular array")
    if len(value) == 0:
        return (0,)
    child_shapes = [_shape(value[index], f"{path}[{index}]") for index in range(len(value))]
    if any(shape != child_shapes[0] for shape in child_shapes[1:]):
        raise RecordingValidationError(f"{path} is ragged; all dimensions must have equal lengths")
    return (len(value),) + child_shapes[0]


def _iter_values(value: Any):
    """Yield scalar values from nested sequences or array-like objects."""
    if hasattr(value, "flat"):
        yield from value.flat
    elif hasattr(value, "__len__") and hasattr(value, "__getitem__") and not isinstance(value, (str, bytes, bytearray)):
        for index in range(len(value)):
            yield from _iter_values(value[index])
    else:
        yield value


def _python_scalar(value: Any) -> Any:
    """Convert NumPy scalar objects to built-ins without requiring NumPy."""
    item = getattr(value, "item", None)
    if callable(item):
        try:
            return item()
        except (ValueError, TypeError):
            pass
    return value


def validate_recording(recording: CSIRecording) -> None:
    """Validate canonical dimensions, values, timestamps, and required metadata."""
    if not isinstance(recording, CSIRecording):
        raise RecordingValidationError("recording must be a CSIRecording instance")

    shape = _shape(recording.csi)
    if len(shape) != 5:
        raise RecordingValidationError(
            "csi must have 5 dimensions [packet, rx, tx, subcarrier, component]; "
            f"received shape {shape}"
        )
    if any(dimension <= 0 for dimension in shape):
        raise RecordingValidationError(f"csi dimensions must all be non-empty; received shape {shape}")
    if shape[-1] not in (1, 2):
        raise RecordingValidationError(
            f"csi component dimension must be 1 (complex) or 2 (real/imaginary); got {shape[-1]}"
        )

    timestamps = recording.timestamps
    if isinstance(timestamps, (str, bytes, bytearray)) or not hasattr(timestamps, "__len__") or not hasattr(
        timestamps, "__getitem__"
    ):
        raise RecordingValidationError("timestamps must be a sequence of finite numeric seconds")
    if len(timestamps) != shape[0]:
        raise RecordingValidationError(
            f"timestamp count ({len(timestamps)}) must equal packet count ({shape[0]})"
        )
    previous = None
    for index in range(len(timestamps)):
        timestamp = _python_scalar(timestamps[index])
        if isinstance(timestamp, bool) or not isinstance(timestamp, numbers.Real):
            raise RecordingValidationError(f"timestamp at packet {index} must be numeric seconds")
        if not math.isfinite(timestamp):
            raise RecordingValidationError(f"timestamp at packet {index} is missing or non-finite")
        if previous is not None and timestamp <= previous:
            raise RecordingValidationError(
                f"timestamps must be strictly increasing; packet {index} ({timestamp}) "
                f"is not greater than the previous timestamp ({previous})"
            )
        previous = timestamp

    required = ("dataset_id", "dataset_version", "recording_id", "source_key", "timestamp_clock")
    if not isinstance(recording.metadata, Mapping):
        raise RecordingValidationError("metadata must be a mapping")
    for field in required:
        value = recording.metadata.get(field)
        if value is None or (isinstance(value, str) and not value.strip()):
            raise RecordingValidationError(f"metadata.{field} is required and must not be empty")
    if recording.metadata.get("component_representation") not in ("complex", "real_imag"):
        raise RecordingValidationError(
            "metadata.component_representation must be 'complex' or 'real_imag'"
        )
    expected_component_count = 1 if recording.metadata["component_representation"] == "complex" else 2
    if shape[-1] != expected_component_count:
        raise RecordingValidationError(
            f"metadata declares {recording.metadata['component_representation']} components "
            f"but csi component dimension is {shape[-1]}"
        )

    representation = recording.metadata["component_representation"]
    for index, raw_value in enumerate(_iter_values(recording.csi)):
        value = _python_scalar(raw_value)
        if value is None:
            raise RecordingValidationError(f"csi contains a missing value at flattened index {index}")
        if isinstance(value, bool) or not isinstance(value, numbers.Number):
            raise RecordingValidationError(f"csi contains a non-numeric value at flattened index {index}")
        if representation == "real_imag" and isinstance(value, numbers.Complex) and not isinstance(value, numbers.Real):
            raise RecordingValidationError(
                f"csi real_imag component at flattened index {index} must be a real numeric value; "
                "complex values are not allowed"
            )
        if representation == "complex" and not (
            isinstance(value, numbers.Complex) and not isinstance(value, numbers.Real)
        ):
            raise RecordingValidationError(
                f"csi complex component at flattened index {index} must be a complex value"
            )
        if isinstance(value, complex):
            valid = math.isfinite(value.real) and math.isfinite(value.imag)
        else:
            valid = math.isfinite(value)
        if not valid:
            raise RecordingValidationError(f"csi contains a non-finite value at flattened index {index}")


def load_recording(recording: CSIRecording) -> CSIRecording:
    """Validate and return the same recording without mutating or copying it.

    This promises non-mutation by the loader, not deep immutability: nested
    arrays and metadata retain their original mutability and identity.
    """
    validate_recording(recording)
    return recording
