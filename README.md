# Baddie.exe

A desktop virtual-makeup mirror. Baddie.exe opens your webcam, detects your
face in real time, and overlays a live, adjustable lipstick effect — all in a
soft pastel-pink, Pinterest / K-beauty inspired desktop UI built with
PySide6.

## Features

- Real-time face landmark detection (MediaPipe Face Mesh)
- Live virtual lipstick with 6 shades: Milk Tea, Blossom, Mauve, Berry,
  Rosy Latte, Plum
- Adjustable lipstick opacity
- Before / After toggle to compare the raw feed against the makeup-applied
  feed
- Save Look — exports the current processed frame as a timestamped PNG into
  `saved_looks/`
- Reset — restores the default shade, opacity, and preview state
- Graceful degradation: the app never crashes if no webcam is available

## Requirements

- Python 3.12
- A webcam

Install dependencies:

```bash
pip install -r requirements.txt
```

## Running

From the project root:

```bash
python app.py
```

## Project structure

```
baddie_exe/
│
├── app.py                 Entry point — wires Makeup, BaddieWindow, and
│                           CameraWidget together and runs the Qt event loop.
├── requirements.txt
├── README.md
│
├── assets/                 Static assets (icons, images), if any.
├── saved_looks/             Where "Save Look" writes PNG exports.
│
└── src/
    ├── __init__.py
    ├── camera.py            Low-level webcam wrapper around cv2.VideoCapture.
    │                         No MediaPipe, makeup, or Qt logic here.
    ├── camera_widget.py      Orchestrates Camera + FaceMeshDetector + Makeup
    │                         on a Qt timer, and pushes frames to the UI.
    ├── face_mesh.py          MediaPipe Face Mesh wrapper (detection +
    │                         optional debug drawing).
    ├── makeup.py             Lipstick rendering: shade colors, opacity,
    │                         and the lip-mask blending logic.
    ├── ui.py                 All PySide6 presentation logic (BaddieWindow).
    │                         Contains zero OpenCV/MediaPipe/NumPy logic.
    ├── widgets.py             Reusable themed widgets: ShadeButton,
    │                         make_card(), pill_button().
    ├── theme.py               Shared color palette, fonts, and sizing
    │                         constants used by ui.py and widgets.py.
    └── utils.py               Shared helpers: saved-look paths/filenames
                              and BGR-frame <-> QImage conversion.
```

## Architecture at a glance

```
app.py
  └─ constructs Makeup, BaddieWindow, CameraWidget
  └─ injects window.makeup / window.camera
  └─ starts the camera, runs the Qt event loop

CameraWidget (camera_widget.py)
  └─ Camera.read()            (camera.py)       -> raw BGR frame
  └─ FaceMeshDetector.detect() (face_mesh.py)    -> landmarks
  └─ Makeup.apply_lipstick()   (makeup.py)       -> processed BGR frame
  └─ frame_to_qimage()         (utils.py)        -> QImage
  └─ window.display_frame(qimage)                -> painted in ui.py

BaddieWindow (ui.py)
  └─ shade buttons  -> change_shade(shade_key)   -> makeup.set_shade()
  └─ opacity slider -> update_opacity(value)     -> makeup.set_opacity()
  └─ Save Look      -> camera.get_current_frame() + camera.save_frame()
  └─ Before/After    -> camera.toggle_before_after()
  └─ Reset          -> makeup.reset() + camera.reset()
```

The UI layer (`ui.py`, `widgets.py`, `theme.py`) never imports `cv2`,
`mediapipe`, or `numpy` directly — all image/vision processing stays inside
`camera.py`, `camera_widget.py`, `face_mesh.py`, and `makeup.py`, with
`utils.py` providing the small shared conversion/path helpers both sides
need.

## Notes

- If no webcam is detected, the app still launches; the preview area shows
  a "Camera not available" placeholder instead of crashing.
- Saved looks are named like `baddie_<shade>_<timestamp>.png` and land in
  `saved_looks/`.