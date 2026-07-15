"""
src
---
Application package for Baddie.exe.

Module map:
    camera.py         Low-level webcam wrapper (cv2.VideoCapture only).
    camera_widget.py   Orchestrates Camera + FaceMeshDetector + Makeup,
                       and pushes processed frames into the UI.
    face_mesh.py       MediaPipe Face Mesh detection wrapper.
    makeup.py          Lipstick color/opacity engine and lip-mask blending.
    ui.py              PySide6 presentation layer (BaddieWindow).
    widgets.py         Reusable themed Qt widgets (ShadeButton, cards, etc).
    theme.py           Shared color palette, fonts, and sizing constants.
    utils.py           Shared helpers (paths, filenames, frame<->QImage).

`app.py`, at the project root, is the only place these modules are wired
together.
"""

__version__ = "1.0.0"