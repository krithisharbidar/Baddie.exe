"""
app.py
------
Application entry point for Baddie.exe.

Responsible for constructing every top-level object and wiring them
together, per the contract established by the other modules:

    Makeup           (src/makeup.py)        - lipstick color/opacity engine
    BaddieWindow     (src/ui.py)            - all Qt presentation logic
    CameraWidget     (src/camera_widget.py) - webcam capture + processing

`ui.py` expects `window.makeup` and `window.camera` to be injected after
construction; that injection happens here, and nowhere else.
"""

import sys

from PySide6.QtWidgets import QApplication

from src.camera_widget import CameraWidget
from src.makeup import Makeup
from src.ui import BaddieWindow


def build_application() -> tuple[QApplication, BaddieWindow, CameraWidget]:
    """Constructs and wires the Qt application, window, and camera controller.

    Returns the QApplication, the window, and the camera controller so
    `main()` can start the camera, show the window, and clean up on exit.
    """
    app = QApplication(sys.argv)

    makeup = Makeup()
    window = BaddieWindow()
    camera = CameraWidget(window=window, makeup=makeup)

    # Inject the shared engine/controller instances that ui.py expects.
    window.makeup = makeup
    window.camera = camera

    return app, window, camera


def main() -> int:
    """Runs Baddie.exe and returns the process exit code."""
    app, window, camera = build_application()

    # Starting the camera is best-effort: if no webcam is available,
    # the UI simply keeps showing its "Camera not available" placeholder
    # instead of crashing the application.
    camera.start_camera()

    # Ensure the webcam and MediaPipe resources are always released,
    # even if the window is closed via the OS window controls.
    app.aboutToQuit.connect(camera.stop_camera)

    window.show()

    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
