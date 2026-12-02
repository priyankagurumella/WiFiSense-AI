"""Original, dependency-free CSI signal operations."""

from .processing import (
    SignalProcessingError,
    extract_amplitude,
    extract_features,
    extract_phase,
    normalize_signal,
    smooth_moving_average,
    unwrap_phase,
)

__all__ = [
    "SignalProcessingError", "extract_amplitude", "extract_features", "extract_phase",
    "normalize_signal", "smooth_moving_average", "unwrap_phase",
]
