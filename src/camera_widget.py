"""
camera_widget.py
-----------------
Camera capture and processing controller for Baddie.exe.

This module owns ALL OpenCV and MediaPipe logic in the application:
    - Opening/reading from the webcam (OpenCV)
    - Running face landmark detection (face_mesh.py)
    - Applying the virtual lipstick effect (makeup.py)
    - Converting the resulting frame into a Qt-friendly QImage
    - Pushing that QImage into the UI via `window.display_frame()`

`ui.py` never touches cv2/numpy/mediapipe directly. This class is the
only bridge between the processing pipeline and the presentation layer.

Expected wiring (done in app.py):
    window = BaddieWindow()
    makeup = Makeup()
    camera = CameraWidget(window=window, makeup=makeup)
    window.makeup = makeup
    window.camera = camera
    camera.start_camera()
    ...
    # on application exit
    camera.stop_camera()

`ui.py`'s BaddieWindow calls, defensively via hasattr(), the following
methods on `window.camera`:
    get_current_frame()      -> required, used by Save Look
    save_frame(frame, path)  -> optional, used by Save Look
    toggle_before_after()    -> optional, used by the Before/After button
    reset()                  -> optional, used by the Reset button
"""

from __future__ import annotations

from typing import Optional

import cv2
import numpy as np
from PySide6.QtCore import QObject, QTimer
from PySide6.QtGui import QImage

from .face_mesh import FaceMeshDetector
from .makeup import Makeup


# --------------------------------------------------------------------------- #
# Constants
# --------------------------------------------------------------------------- #

DEFAULT_CAMERA_INDEX = 0
TARGET_FPS = 30
FRAME_INTERVAL_MS = int(1000 / TARGET_FPS)

# Mirrors the feed so the user sees themselves as in a mirror, not
# reversed like a photo taken of them.
MIRROR_FEED = True


class CameraWidget(QObject):
    """Drives the webcam, runs makeup processing, and feeds the UI.

    This is intentionally NOT a QWidget: it holds no visual layout of
    its own. `ui.py` owns the `camera_label` that frames are painted
    into; this class only produces frames and calls back into the
    window to display them, keeping OpenCV fully out of the UI layer.
    """

    def __init__(
        self,
        window,
        makeup: Makeup,
        camera_index: int = DEFAULT_CAMERA_INDEX,
        face_detector: Optional[FaceMeshDetector] = None,
        parent: Optional[QObject] = None,
    ) -> None:
        super().__init__(parent)

        self.window = window
        self.makeup = makeup
        self.camera_index = camera_index
        self.face_detector = face_detector or FaceMeshDetector()

        self._capture: Optional[cv2.VideoCapture] = None
        self._current_frame: Optional[np.ndarray] = None
        self._raw_frame: Optional[np.ndarray] = None
        self._show_original = False
        self._camera_available = False

        self._timer = QTimer(self)
        self._timer.setInterval(FRAME_INTERVAL_MS)
        self._timer.timeout.connect(self._update_frame)

    # ------------------------------------------------------------------ #
    # Lifecycle
    # ------------------------------------------------------------------ #

    def start_camera(self) -> bool:
        """Opens the webcam and starts the capture/processing loop.

        Returns True if the camera opened successfully, False otherwise.
        Never raises: if the webcam can't be opened, the UI simply keeps
        showing its "Camera not available" placeholder text.
        """
        try:
            capture = cv2.VideoCapture(self.camera_index)
        except Exception:
            capture = None

        if capture is None or not capture.isOpened():
            self._camera_available = False
            if capture is not None:
                capture.release()
            return False

        self._capture = capture
        self._camera_available = True
        self._timer.start()
        return True

    def stop_camera(self) -> None:
        """Stops the capture loop and releases all camera/MediaPipe resources.

        Safe to call multiple times and safe to call even if the camera
        was never successfully opened. Should be called by app.py on
        application shutdown.
        """
        self._timer.stop()

        if self._capture is not None:
            self._capture.release()
            self._capture = None

        self.face_detector.close()
        self._camera_available = False

    def is_available(self) -> bool:
        """Returns whether the webcam is currently open and streaming."""
        return self._camera_available

    # ------------------------------------------------------------------ #
    # Frame processing loop
    # ------------------------------------------------------------------ #

    def _update_frame(self) -> None:
        """Reads one frame, applies makeup, and forwards it to the UI.

        Runs on every QTimer tick. Any failure here disables further
        ticking rather than raising into Qt's event loop, so a flaky
        camera can never crash the application.
        """
        if self._capture is None:
            return

        success, frame = self._capture.read()

        if not success or frame is None:
            return

        if MIRROR_FEED:
            frame = cv2.flip(frame, 1)

        try:
            processed_frame = self._process_frame(frame)
        except Exception:
            # If a single frame fails to process (e.g. a transient
            # MediaPipe hiccup), fall back to showing the raw frame
            # instead of dropping/crashing.
            processed_frame = frame

        self._raw_frame = frame
        self._current_frame = processed_frame

        frame_to_display = self._raw_frame if self._show_original else self._current_frame
        self._push_frame_to_ui(frame_to_display)

    def _process_frame(self, frame: np.ndarray) -> np.ndarray:
        """Runs face detection and applies the lipstick effect.

        Returns the frame unchanged if no face is detected, so the
        preview never freezes or blanks out when a face temporarily
        leaves the frame.
        """
        results = self.face_detector.detect(frame)

        if not results.multi_face_landmarks:
            return frame

        # Only the first detected face is made up (max_num_faces=1 by
        # default in FaceMeshDetector), matching a single-user mirror
        # use case.
        face_landmarks = results.multi_face_landmarks[0]

        return self.makeup.apply_lipstick(frame, face_landmarks)

    def _push_frame_to_ui(self, frame: np.ndarray) -> None:
        """Converts a BGR OpenCV frame to QImage and hands it to the window."""
        if not hasattr(self.window, "display_frame"):
            return

        height, width, channels = frame.shape
        bytes_per_line = channels * width

        qt_image = QImage(
            frame.data,
            width,
            height,
            bytes_per_line,
            QImage.Format_BGR888,
        ).copy()  # copy() detaches from the OpenCV buffer before it's reused

        self.window.display_frame(qt_image)

    # ------------------------------------------------------------------ #
    # Methods called defensively by ui.py
    # ------------------------------------------------------------------ #

    def get_current_frame(self) -> Optional[np.ndarray]:
        """Returns the latest processed (makeup-applied) BGR frame, or None.

        Used by `BaddieWindow.save_image()` in ui.py. Returning a copy
        protects the saved frame from being mutated by the next
        capture tick.
        """
        if self._current_frame is None:
            return None

        return self._current_frame.copy()

    def save_frame(self, frame: np.ndarray, file_path: str) -> None:
        """Persists a BGR frame to disk as an image file.

        Used by `BaddieWindow.save_image()` in ui.py so that ui.py
        never has to import cv2 itself.
        """
        cv2.imwrite(file_path, frame)

    def toggle_before_after(self) -> None:
        """Flips between showing the raw feed and the makeup-applied feed.

        Used by the Before/After button in ui.py. Only affects what is
        displayed live; `get_current_frame()` always returns the
        processed frame so Save Look keeps saving the actual look.
        """
        self._show_original = not self._show_original

    def reset(self) -> None:
        """Restores the live preview to the processed (after) view.

        Used by the Reset button in ui.py. Does not touch the makeup
        engine itself; `BaddieWindow.reset_makeup()` already resets
        `window.makeup` separately.
        """
        self._show_original = False

