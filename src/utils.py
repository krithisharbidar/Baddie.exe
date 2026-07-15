"""
utils.py
--------
Small, shared helper functions used across the project so that logic
like "where do saved looks go" or "how do we turn a BGR frame into a
QImage" lives in exactly one place instead of being duplicated between
`camera_widget.py` and `ui.py`.
"""

from __future__ import annotations

import os
from datetime import datetime
from typing import Optional

import cv2
import numpy as np
from PySide6.QtGui import QImage

SAVED_LOOKS_DIRNAME = "saved_looks"
TIMESTAMP_FORMAT = "%Y%m%d_%H%M%S"
LOOK_FILENAME_PREFIX = "baddie"
LOOK_FILE_EXTENSION = ".png"


def get_project_root() -> str:
    """Returns the absolute path to the project root (the folder
    containing `app.py`, one level above `src/`)."""
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def get_saved_looks_dir() -> str:
    """Returns the absolute path to the `saved_looks/` directory."""
    return os.path.join(get_project_root(), SAVED_LOOKS_DIRNAME)


def ensure_directory(path: str) -> None:
    """Creates `path` (and any missing parents) if it doesn't exist yet."""
    os.makedirs(path, exist_ok=True)


def generate_look_filename(shade_key: Optional[str]) -> str:
    """Builds a timestamped, shade-tagged filename for a saved look.

    Example: "baddie_mauve_20260715_143210.png"
    """
    timestamp = datetime.now().strftime(TIMESTAMP_FORMAT)
    shade_suffix = shade_key if shade_key else "look"
    return f"{LOOK_FILENAME_PREFIX}_{shade_suffix}_{timestamp}{LOOK_FILE_EXTENSION}"


def frame_to_qimage(frame: np.ndarray) -> QImage:
    """Converts a BGR (or grayscale) OpenCV frame into a Qt `QImage`.

    Always returns a *copy*, fully detached from the original NumPy
    buffer, so it remains valid after the source frame is reused or
    garbage collected by the next capture tick.
    """
    if frame.ndim == 2:
        height, width = frame.shape
        bytes_per_line = width
        image_format = QImage.Format_Grayscale8
    else:
        height, width, channels = frame.shape
        bytes_per_line = channels * width
        image_format = QImage.Format_BGR888

    return QImage(frame.data, width, height, bytes_per_line, image_format).copy()


def save_frame_to_disk(frame: np.ndarray, file_path: str) -> None:
    """Writes a BGR frame to disk as an image, creating parent folders
    as needed. Raises on failure so callers can surface the error."""
    ensure_directory(os.path.dirname(file_path))

    success = cv2.imwrite(file_path, frame)

    if not success:
        raise IOError(f"Failed to write image to: {file_path}")