"""sentry-uav: SENTRY UAV trajectory prediction toolkit.

Public top-level API. Heavy submodules (core, viz, detect, cli) are imported
on first use to keep ``import sentry_uav`` light enough for downstream
applications that only need the lower-level building blocks.
"""

from __future__ import annotations

__version__ = "0.0.0"

from sentry_uav.calibration import (
    DEFAULT_TAU,
    find_temperature,
    picp_from_mahalanobis,
)
from sentry_uav.core import SentryInferenceStream, SentryPredictor
from sentry_uav.errors import SentryError
from sentry_uav.io.detections import (
    Detection,
    DetectionsBundle,
    VideoMeta,
    load_detections,
    save_detections,
)
from sentry_uav.io.result import (
    FramePrediction,
    Prediction,
    ProbeParams,
    Result,
    SignalBox,
    load_result,
    save_result,
)
from sentry_uav.probe import PROBE
from sentry_uav.signal import SIGNAL
from sentry_uav.signatures import extract as extract_signature

__all__ = [
    "DEFAULT_TAU",
    "Detection",
    "DetectionsBundle",
    "FramePrediction",
    "PROBE",
    "Prediction",
    "ProbeParams",
    "Result",
    "SIGNAL",
    "SentryError",
    "SentryInferenceStream",
    "SentryPredictor",
    "SignalBox",
    "VideoMeta",
    "__version__",
    "extract_signature",
    "find_temperature",
    "load_detections",
    "load_result",
    "picp_from_mahalanobis",
    "save_detections",
    "save_result",
]
