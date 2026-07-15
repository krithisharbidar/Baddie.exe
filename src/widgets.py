"""
widgets.py
----------
Reusable, theme-aware PySide6 widgets shared across the UI.

Nothing in this file touches OpenCV, MediaPipe, or application logic —
it only builds and styles generic Qt widgets (a circular shade swatch
button, a rounded "card" container, and a pill-shaped action button)
that `ui.py` composes into the full window.
"""

from __future__ import annotations

from typing import Optional

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame,
    QGraphicsDropShadowEffect,
    QPushButton,
    QWidget,
)

from .theme import (
    BUTTON_RADIUS,
    CARD_RADIUS,
    CARD_SHADOW_BLUR,
    CARD_SHADOW_Y_OFFSET,
    COLOR_ACCENT_TEXT,
    COLOR_BACKGROUND,
    COLOR_BORDER,
    COLOR_CARD,
    COLOR_PRIMARY_PINK,
    COLOR_PRIMARY_PINK_DARK,
    COLOR_WHITE,
    SHADE_BUTTON_SIZE,
)


class ShadeButton(QPushButton):
    """A circular swatch button representing a single lip shade.

    Stores its own internal shade key (e.g. "milk_tea", matching
    `Makeup.colors` in makeup.py), a human-friendly display name (e.g.
    "Milk Tea"), and the swatch color, so the parent window can query
    any of them without needing a separate lookup table.
    """

    def __init__(
        self,
        shade_key: str,
        display_name: str,
        hex_color: str,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self.shade_key = shade_key
        self.display_name = display_name
        self.hex_color = hex_color

        self.setFixedSize(SHADE_BUTTON_SIZE, SHADE_BUTTON_SIZE)
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip(display_name)
        self.setCheckable(True)
        self.setProperty("selected", False)
        self._apply_style()

    def _apply_style(self) -> None:
        """Applies the circular swatch stylesheet for this button."""
        radius = SHADE_BUTTON_SIZE // 2
        self.setStyleSheet(
            f"""
            QPushButton {{
                background-color: {self.hex_color};
                border-radius: {radius}px;
                border: 3px solid {COLOR_WHITE};
            }}
            QPushButton:hover {{
                border: 3px solid {COLOR_PRIMARY_PINK_DARK};
            }}
            QPushButton[selected="true"] {{
                border: 3px solid {COLOR_ACCENT_TEXT};
            }}
            """
        )

    def set_selected(self, selected: bool) -> None:
        """Toggles the visual 'selected' state and forces a style refresh."""
        self.setChecked(selected)
        self.setProperty("selected", selected)
        self.style().unpolish(self)
        self.style().polish(self)


def make_card(radius: int = CARD_RADIUS) -> QFrame:
    """Creates a rounded white 'card' container with a soft drop shadow."""
    card = QFrame()
    card.setStyleSheet(
        f"""
        QFrame {{
            background-color: {COLOR_CARD};
            border-radius: {radius}px;
        }}
        """
    )
    shadow = QGraphicsDropShadowEffect()
    shadow.setBlurRadius(CARD_SHADOW_BLUR)
    shadow.setXOffset(0)
    shadow.setYOffset(CARD_SHADOW_Y_OFFSET)
    shadow.setColor(Qt.gray)
    card.setGraphicsEffect(shadow)
    return card


def pill_button(text: str, primary: bool = True) -> QPushButton:
    """Creates a large, rounded, pill-shaped action button."""
    button = QPushButton(text)
    button.setCursor(Qt.PointingHandCursor)
    button.setMinimumHeight(48)
    background = COLOR_PRIMARY_PINK if primary else COLOR_WHITE
    text_color = COLOR_WHITE if primary else COLOR_ACCENT_TEXT
    border = "none" if primary else f"2px solid {COLOR_BORDER}"
    hover_bg = COLOR_PRIMARY_PINK_DARK if primary else COLOR_BACKGROUND
    button.setStyleSheet(
        f"""
        QPushButton {{
            background-color: {background};
            color: {text_color};
            border: {border};
            border-radius: {BUTTON_RADIUS}px;
            font-size: 14px;
            font-weight: 600;
            padding: 10px 18px;
        }}
        QPushButton:hover {{
            background-color: {hover_bg};
        }}
        QPushButton:pressed {{
            background-color: {COLOR_PRIMARY_PINK_DARK};
        }}
        """
    )
    return button