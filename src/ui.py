
"""
ui.py
-----
Presentation layer for Baddie.exe.

This module builds the entire visual interface of the application using
PySide6 only. It contains ZERO OpenCV / MediaPipe logic. All camera
capture and frame processing lives in `camera_widget.py`; all makeup
rendering logic lives in `makeup.py`. This file only exposes the widgets
those modules need (a QLabel to paint frames into, buttons, sliders,
etc.) and wires up simple UI-level behaviour (shade selection, opacity
label updates, save/reset/compare actions).

`app.py` is expected to construct a `BaddieWindow`, then inject:
    window.makeup  -> an instance of the makeup engine (makeup.py)
    window.camera  -> an instance of the camera controller (camera_widget.py)

The window is defensive: if `self.camera` or `self.makeup` are not yet
injected (or are None / missing expected methods), the UI degrades
gracefully instead of crashing.
"""

from __future__ import annotations

import os
from datetime import datetime
from typing import Dict, Optional

from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QFont, QImage, QPixmap
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from .theme import (
    CAMERA_LABEL_MIN_SIZE,
    CARD_RADIUS,
    COLOR_ACCENT_TEXT,
    COLOR_BACKGROUND,
    COLOR_CARD,
    COLOR_MUTED_TEXT,
    COLOR_PRIMARY_PINK,
    COLOR_PRIMARY_PINK_DARK,
    COLOR_SLIDER_TRACK,
    COLOR_WHITE,
    FONT_FAMILY,
    SIDEBAR_WIDTH,
    WINDOW_MIN_HEIGHT,
    WINDOW_MIN_WIDTH,
)
from .widgets import ShadeButton, make_card, pill_button


# --------------------------------------------------------------------------- #
# Constants
# --------------------------------------------------------------------------- #

DEFAULT_OPACITY_PERCENT = 60

# Lip shade catalogue. Keys MUST match `Makeup.colors` in makeup.py exactly,
# since these keys are passed straight through to `self.makeup.set_shade()`.
# Hex values here are the BGR colors from makeup.py converted to RGB hex,
# so the swatch buttons look identical to the actual lipstick effect.
SHADE_COLORS: Dict[str, str] = {
    "milk_tea": "#D6B6A5",
    "blossom": "#F4A7B9",
    "mauve": "#BE7B95",
    "berry": "#914B63",
    "rosy_latte": "#C88FA7",
    "plum": "#6B4762",
}

# Human-friendly labels shown in the UI for each internal shade key.
SHADE_DISPLAY_NAMES: Dict[str, str] = {
    "milk_tea": "Milk Tea",
    "blossom": "Blossom",
    "mauve": "Mauve",
    "berry": "Berry",
    "rosy_latte": "Rosy Latte",
    "plum": "Plum",
}

# The shade selected by default when the window opens or is reset.
DEFAULT_SHADE_KEY = "mauve"

SAVED_LOOKS_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "saved_looks"
)


# --------------------------------------------------------------------------- #
# Main Window
# --------------------------------------------------------------------------- #

class BaddieWindow(QMainWindow):
    """Main application window for Baddie.exe.

    Exposes the following attributes for `app.py` / `camera_widget.py` /
    `makeup.py` to use:
        self.camera_label   -> QLabel where camera frames are painted
        self.opacity_slider -> QSlider controlling lipstick opacity
        self.currentShade   -> QLabel showing the selected shade's name
        self.saveBtn        -> QPushButton to save the current look
        self.compareBtn     -> QPushButton to toggle before/after view
        self.resetBtn       -> QPushButton to reset makeup state
        self.shades         -> dict[str, ShadeButton] of all shade swatches
        self.makeup         -> injected by app.py (makeup engine instance)
        self.camera         -> injected by app.py (camera controller instance)
    """

    def __init__(self) -> None:
        super().__init__()

        # These are expected to be injected by app.py after construction.
        # Declared here so attribute access never raises AttributeError.
        self.makeup = None
        self.camera = None

        self._selected_shade: Optional[str] = None
        self.shades: Dict[str, ShadeButton] = {}

        self.setWindowTitle("Baddie.exe")
        self.setMinimumSize(QSize(WINDOW_MIN_WIDTH, WINDOW_MIN_HEIGHT))
        self.setStyleSheet(f"QMainWindow {{ background-color: {COLOR_BACKGROUND}; }}")

        self._build_ui()
        self._connect_signals()

        # Default UI state (mirrors Makeup's own default shade/opacity).
        self.change_shade(DEFAULT_SHADE_KEY)
        self.opacity_slider.setValue(DEFAULT_OPACITY_PERCENT)

    # ------------------------------------------------------------------ #
    # UI construction
    # ------------------------------------------------------------------ #

    def _build_ui(self) -> None:
        """Assembles the full window layout: left camera pane + right sidebar."""
        central_widget = QWidget()
        root_layout = QHBoxLayout(central_widget)
        root_layout.setContentsMargins(28, 28, 28, 28)
        root_layout.setSpacing(24)

        root_layout.addWidget(self._build_left_panel(), stretch=3)
        root_layout.addWidget(self._build_right_sidebar(), stretch=0)

        self.setCentralWidget(central_widget)

    def _build_left_panel(self) -> QWidget:
        """Builds the left side: title, subtitle, and the camera preview card."""
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)

        title = QLabel("Baddie.exe")
        title_font = QFont(FONT_FAMILY, 30, QFont.Bold)
        title.setFont(title_font)
        title.setStyleSheet(f"color: {COLOR_ACCENT_TEXT};")

        subtitle = QLabel("girliesss serving looks one shade at a time")
        subtitle_font = QFont(FONT_FAMILY, 12)
        subtitle.setFont(subtitle_font)
        subtitle.setStyleSheet(f"color: {COLOR_MUTED_TEXT};")

        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addSpacing(18)
        layout.addWidget(self._build_camera_card(), stretch=1)

        return panel

    def _build_camera_card(self) -> QFrame:
        """Builds the rounded camera preview card containing `camera_label`."""
        card = make_card()
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(16, 16, 16, 16)

        self.camera_label = QLabel("Camera not available")
        self.camera_label.setAlignment(Qt.AlignCenter)
        self.camera_label.setMinimumSize(CAMERA_LABEL_MIN_SIZE, CAMERA_LABEL_MIN_SIZE)
        self.camera_label.setScaledContents(False)
        self.camera_label.setStyleSheet(
            f"""
            QLabel {{
                background-color: {COLOR_BACKGROUND};
                color: {COLOR_MUTED_TEXT};
                border-radius: {CARD_RADIUS - 6}px;
                font-size: 14px;
            }}
            """
        )

        card_layout.addWidget(self.camera_label)
        return card

    def _build_right_sidebar(self) -> QFrame:
        """Builds the right sidebar: shades, opacity control, and action buttons."""
        sidebar = make_card()
        sidebar.setFixedWidth(SIDEBAR_WIDTH)

        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(24, 28, 24, 28)
        layout.setSpacing(16)

        heading = QLabel("Lip Collection")
        heading.setFont(QFont(FONT_FAMILY, 18, QFont.Bold))
        heading.setStyleSheet(f"color: {COLOR_ACCENT_TEXT};")
        layout.addWidget(heading)

        layout.addWidget(self._build_shade_grid())

        self.currentShade = QLabel("Selected: —")
        self.currentShade.setFont(QFont(FONT_FAMILY, 12, QFont.Medium))
        self.currentShade.setStyleSheet(f"color: {COLOR_MUTED_TEXT}; margin-top: 4px;")
        layout.addWidget(self.currentShade)

        layout.addSpacing(8)
        layout.addWidget(self._build_opacity_section())
        layout.addSpacing(12)
        layout.addStretch(1)
        layout.addWidget(self._build_action_buttons())

        return sidebar

    def _build_shade_grid(self) -> QWidget:
        """Builds the 6 circular shade swatch buttons in a responsive grid."""
        container = QWidget()
        grid_layout = QVBoxLayout(container)
        grid_layout.setContentsMargins(0, 8, 0, 8)
        grid_layout.setSpacing(12)

        shade_keys = list(SHADE_COLORS.keys())
        buttons_per_row = 3

        for row_start in range(0, len(shade_keys), buttons_per_row):
            row_widget = QWidget()
            row_layout = QHBoxLayout(row_widget)
            row_layout.setContentsMargins(0, 0, 0, 0)
            row_layout.setSpacing(14)
            row_layout.addStretch(1)

            for shade_key in shade_keys[row_start:row_start + buttons_per_row]:
                display_name = SHADE_DISPLAY_NAMES[shade_key]
                button = ShadeButton(shade_key, display_name, SHADE_COLORS[shade_key])
                button.clicked.connect(
                    lambda _checked=False, key=shade_key: self.change_shade(key)
                )
                self.shades[shade_key] = button
                row_layout.addWidget(button)

            row_layout.addStretch(1)
            grid_layout.addWidget(row_widget)

        return container

    def _build_opacity_section(self) -> QWidget:
        """Builds the opacity slider row along with its percentage label."""
        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)

        label_row = QWidget()
        label_row_layout = QHBoxLayout(label_row)
        label_row_layout.setContentsMargins(0, 0, 0, 0)

        opacity_title = QLabel("Opacity")
        opacity_title.setFont(QFont(FONT_FAMILY, 12, QFont.DemiBold))
        opacity_title.setStyleSheet(f"color: {COLOR_ACCENT_TEXT};")

        self.opacityValueLabel = QLabel(f"{DEFAULT_OPACITY_PERCENT}%")
        self.opacityValueLabel.setFont(QFont(FONT_FAMILY, 12))
        self.opacityValueLabel.setStyleSheet(f"color: {COLOR_MUTED_TEXT};")
        self.opacityValueLabel.setAlignment(Qt.AlignRight)

        label_row_layout.addWidget(opacity_title)
        label_row_layout.addStretch(1)
        label_row_layout.addWidget(self.opacityValueLabel)

        self.opacity_slider = QSlider(Qt.Horizontal)
        self.opacity_slider.setRange(0, 100)
        self.opacity_slider.setValue(DEFAULT_OPACITY_PERCENT)
        self.opacity_slider.setStyleSheet(
            f"""
            QSlider::groove:horizontal {{
                height: 6px;
                background: {COLOR_SLIDER_TRACK};
                border-radius: 3px;
            }}
            QSlider::handle:horizontal {{
                background: {COLOR_PRIMARY_PINK_DARK};
                width: 18px;
                height: 18px;
                margin: -6px 0;
                border-radius: 9px;
            }}
            QSlider::sub-page:horizontal {{
                background: {COLOR_PRIMARY_PINK};
                border-radius: 3px;
            }}
            """
        )

        layout.addWidget(label_row)
        layout.addWidget(self.opacity_slider)
        return container

    def _build_action_buttons(self) -> QWidget:
        """Builds the Save / Compare / Reset action buttons stacked vertically."""
        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        self.saveBtn = pill_button("Save Look", primary=True)
        self.compareBtn = pill_button("Before / After", primary=False)
        self.resetBtn = pill_button("Reset", primary=False)

        layout.addWidget(self.saveBtn)
        layout.addWidget(self.compareBtn)
        layout.addWidget(self.resetBtn)
        return container

    # ------------------------------------------------------------------ #
    # Signal wiring
    # ------------------------------------------------------------------ #

    def _connect_signals(self) -> None:
        """Connects widget signals to their handler methods."""
        self.opacity_slider.valueChanged.connect(self.update_opacity)
        self.saveBtn.clicked.connect(self.save_image)
        self.compareBtn.clicked.connect(self._toggle_before_after)
        self.resetBtn.clicked.connect(self.reset_makeup)

    # ------------------------------------------------------------------ #
    # Public slot methods
    # ------------------------------------------------------------------ #

    def change_shade(self, shade_key: str) -> None:
        """Selects a new lip shade.

        `shade_key` must be one of the internal snake_case keys defined in
        `SHADE_COLORS` (e.g. "milk_tea"), which match `Makeup.colors` in
        makeup.py exactly. Updates the visual selection state of the shade
        buttons, updates the "Selected: ..." label, and forwards the choice
        to the makeup engine via `Makeup.set_shade(shade_key)` if injected.
        """
        if shade_key not in SHADE_COLORS:
            return

        self._selected_shade = shade_key

        for key, button in self.shades.items():
            button.set_selected(key == shade_key)

        self.currentShade.setText(f"Selected: {SHADE_DISPLAY_NAMES[shade_key]}")

        if self.makeup is not None and hasattr(self.makeup, "set_shade"):
            try:
                self.makeup.set_shade(shade_key)
            except Exception:
                # Makeup engine failures should never crash the UI.
                pass

    def update_opacity(self, value: int) -> None:
        """Reflects the slider value in the percentage label and pushes it
        down to the makeup engine, if available."""
        self.opacityValueLabel.setText(f"{value}%")

        if self.makeup is not None and hasattr(self.makeup, "set_opacity"):
            try:
                self.makeup.set_opacity(value / 100.0)
            except Exception:
                pass

    def save_image(self) -> None:
        """Saves the latest processed camera frame to the `saved_looks` folder.

        Relies on `self.camera.get_current_frame()`, which must return a
        BGR NumPy array (as produced by OpenCV) or None. Displays a
        friendly message box on success or failure instead of crashing.
        """
        if self.camera is None or not hasattr(self.camera, "get_current_frame"):
            self._show_message(
                "Camera Unavailable",
                "No camera is connected, so there is nothing to save yet.",
                warning=True,
            )
            return

        try:
            frame = self.camera.get_current_frame()
        except Exception as error:
            self._show_message("Save Failed", f"Could not read the camera frame: {error}", warning=True)
            return

        if frame is None:
            self._show_message(
                "Nothing to Save",
                "No frame is currently available from the camera.",
                warning=True,
            )
            return

        try:
            os.makedirs(SAVED_LOOKS_DIR, exist_ok=True)
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            shade_suffix = self._selected_shade if self._selected_shade else "look"
            file_name = f"baddie_{shade_suffix}_{timestamp}.png"
            file_path = os.path.join(SAVED_LOOKS_DIR, file_name)

            # Deliberately avoid importing cv2 here: ask the camera module,
            # which already owns OpenCV, to persist the frame if it knows
            # how; otherwise fall back to a Qt-based save so ui.py stays
            # free of image-processing dependencies.
            if hasattr(self.camera, "save_frame"):
                self.camera.save_frame(frame, file_path)
            else:
                self._save_frame_via_qt(frame, file_path)

            self._show_message("Look Saved", f"Saved to:\n{file_path}")
        except Exception as error:
            self._show_message("Save Failed", f"An error occurred while saving: {error}", warning=True)

    def reset_makeup(self) -> None:
        """Resets shade selection, opacity, and the makeup/camera state."""
        self.opacity_slider.setValue(DEFAULT_OPACITY_PERCENT)
        self.change_shade(DEFAULT_SHADE_KEY)

        if self.makeup is not None and hasattr(self.makeup, "reset"):
            try:
                self.makeup.reset()
            except Exception:
                pass

        if self.camera is not None and hasattr(self.camera, "reset"):
            try:
                self.camera.reset()
            except Exception:
                pass

    # ------------------------------------------------------------------ #
    # Internal helpers
    # ------------------------------------------------------------------ #

    def _toggle_before_after(self) -> None:
        """Delegates before/after toggling to the camera controller."""
        if self.camera is not None and hasattr(self.camera, "toggle_before_after"):
            try:
                self.camera.toggle_before_after()
            except Exception:
                pass

    def _save_frame_via_qt(self, frame, file_path: str) -> None:
        """Fallback saver: converts a BGR NumPy frame to PNG using Qt only.

        This keeps ui.py free of a direct OpenCV/NumPy dependency for
        anything beyond simple array shape inspection, used only when the
        camera module does not provide its own `save_frame` method.
        """
        height, width, channels = frame.shape
        bytes_per_line = channels * width
        image_format = QImage.Format_BGR888 if channels == 3 else QImage.Format_Grayscale8
        qt_image = QImage(frame.data, width, height, bytes_per_line, image_format)
        QPixmap.fromImage(qt_image).save(file_path, "PNG")

    def _show_message(self, title: str, message: str, warning: bool = False) -> None:
        """Displays a small themed message box for save/error feedback."""
        box = QMessageBox(self)
        box.setWindowTitle(title)
        box.setText(message)
        box.setIcon(QMessageBox.Warning if warning else QMessageBox.Information)
        box.setStyleSheet(
            f"""
            QMessageBox {{
                background-color: {COLOR_CARD};
            }}
            QLabel {{
                color: {COLOR_ACCENT_TEXT};
                font-size: 13px;
            }}
            QPushButton {{
                background-color: {COLOR_PRIMARY_PINK};
                color: {COLOR_WHITE};
                border-radius: 10px;
                padding: 6px 16px;
            }}
            """
        )
        box.exec()

    # ------------------------------------------------------------------ #
    # Frame display helper (used by camera_widget.py via app.py wiring)
    # ------------------------------------------------------------------ #

    def display_frame(self, qt_image: QImage) -> None:
        """Paints a pre-converted QImage onto the camera preview label.

        `camera_widget.py` is responsible for converting OpenCV/NumPy
        frames into a `QImage` (or `QPixmap`); this method only handles
        placing it into the label and scaling it to fit the card.
        """
        pixmap = QPixmap.fromImage(qt_image)
        scaled_pixmap = pixmap.scaled(
            self.camera_label.size(),
            Qt.KeepAspectRatio,
            Qt.SmoothTransformation,
        )
        self.camera_label.setPixmap(scaled_pixmap)