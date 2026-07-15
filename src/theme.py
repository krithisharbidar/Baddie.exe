
"""
theme.py
--------
Central visual theme for Baddie.exe: a pastel pink/white, Korean-beauty
and Rhode/Rare-Beauty inspired palette, plus shared sizing constants.

Every module that touches styling (`ui.py`, `widgets.py`) imports its
colors and dimensions from here so the look stays consistent and can be
re-skinned from a single place.
"""

# --------------------------------------------------------------------------- #
# Colors
# --------------------------------------------------------------------------- #

COLOR_BACKGROUND = "#FFF5F7"
COLOR_CARD = "#FFFFFF"
COLOR_WHITE = "#FFFFFF"
COLOR_PRIMARY_PINK = "#F7B6C2"
COLOR_PRIMARY_PINK_DARK = "#E893A5"
COLOR_ACCENT_TEXT = "#5C3A44"
COLOR_MUTED_TEXT = "#9B7C84"
COLOR_BORDER = "#F3D9DF"
COLOR_SLIDER_TRACK = "#F6DDE3"

# --------------------------------------------------------------------------- #
# Typography
# --------------------------------------------------------------------------- #

FONT_FAMILY = "Segoe UI"

FONT_SIZE_TITLE = 30
FONT_SIZE_SUBTITLE = 12
FONT_SIZE_HEADING = 18
FONT_SIZE_BODY = 13
FONT_SIZE_LABEL = 12
FONT_SIZE_BUTTON = 14

# --------------------------------------------------------------------------- #
# Shape & sizing
# --------------------------------------------------------------------------- #

CARD_RADIUS = 24
BUTTON_RADIUS = 18
SHADE_BUTTON_SIZE = 52
SIDEBAR_WIDTH = 340
CAMERA_LABEL_MIN_SIZE = 480
WINDOW_MIN_WIDTH = 1100
WINDOW_MIN_HEIGHT = 700

CARD_SHADOW_BLUR = 30
CARD_SHADOW_Y_OFFSET = 8