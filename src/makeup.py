
import cv2
import numpy as np


class Makeup:
    """
    Applies virtual makeup effects.
    Currently supports:
        - Lipstick
    """

    # -----------------------------
    # Lip Landmarks
    # -----------------------------

    OUTER_LIPS = [
        61, 146, 91, 181, 84, 17,
        314, 405, 321, 375,
        291, 308, 324, 318,
        402, 317, 14, 87,
        178, 88, 95, 185,
        40, 39, 37, 0,
        267, 269, 270, 409
    ]

    INNER_LIPS = [
        78, 95, 88, 178,
        87, 14, 317, 402,
        318, 324, 308, 415,
        310, 311, 312, 13,
        82, 81, 80, 191
    ]

    # -----------------------------
    # Defaults
    # -----------------------------
    # These mirror the defaults ui.py assumes on startup and on reset
    # (DEFAULT_SHADE_KEY = "mauve", DEFAULT_OPACITY_PERCENT = 60).

    DEFAULT_SHADE = "mauve"

    DEFAULT_OPACITY = 0.60

    def __init__(self):

        # OpenCV uses BGR
        self.colors = {

            "milk_tea": (165, 182, 214),

            "blossom": (185, 167, 244),

            "mauve": (149, 123, 190),

            "berry": (99, 75, 145),

            "rosy_latte": (167, 143, 200),

            "plum": (98, 71, 107)

        }

        self.current_shade = self.DEFAULT_SHADE

        self.current_color = self.colors[self.current_shade]

        self.opacity = self.DEFAULT_OPACITY

    # ------------------------------------------

    def _landmarks_to_points(
        self,
        landmarks,
        indexes,
        width,
        height
    ):

        points = []

        for idx in indexes:

            landmark = landmarks.landmark[idx]

            x = int(landmark.x * width)

            y = int(landmark.y * height)

            points.append([x, y])

        return np.array(points, np.int32)

    # ------------------------------------------

    def apply_lipstick(
        self,
        frame,
        face_landmarks
    ):

        h, w = frame.shape[:2]

        outer = self._landmarks_to_points(
            face_landmarks,
            self.OUTER_LIPS,
            w,
            h
        )

        inner = self._landmarks_to_points(
            face_landmarks,
            self.INNER_LIPS,
            w,
            h
        )

        # --------------------------
        # Mask
        # --------------------------

        mask = np.zeros((h, w), dtype=np.uint8)

        cv2.fillPoly(mask, [outer], 255)

        cv2.fillPoly(mask, [inner], 0)

        mask = cv2.GaussianBlur(
            mask,
            (31, 31),
            12
        )

        # --------------------------
        # Lipstick Layer
        # --------------------------

        lipstick = np.zeros_like(frame)

        lipstick[:] = self.current_color

        alpha = (
            mask.astype(np.float32) / 255.0
        ) * self.opacity

        alpha = cv2.merge([alpha, alpha, alpha])

        output = frame.astype(np.float32)

        lipstick = lipstick.astype(np.float32)

        output = (
            output * (1 - alpha)
            + lipstick * alpha
        )

        return np.clip(
            output,
            0,
            255
        ).astype(np.uint8)

    # ------------------------------------------

    def set_shade(self, shade):
        """Selects the active lipstick shade.

        `shade` must be one of the snake_case keys in `self.colors`
        (e.g. "milk_tea", "mauve"). This is exactly what ui.py's
        `change_shade()` passes in, so no name translation is needed
        here. Unknown shades are silently ignored so a bad value from
        the UI can never crash the makeup engine.
        """

        if shade in self.colors:

            self.current_shade = shade

            self.current_color = self.colors[shade]

    # ------------------------------------------

    def set_opacity(self, opacity):
        """Sets lipstick opacity.

        `opacity` is expected in the 0.0-1.0 range, which is exactly
        what ui.py sends (`slider_value / 100.0`). Values outside that
        range are clamped instead of raising, since a slider can never
        produce an out-of-range value but this keeps the engine safe
        for any other caller too.
        """

        self.opacity = max(
            0.0,
            min(
                opacity,
                1.0
            )
        )

    # ------------------------------------------

    def reset(self):
        """Restores the default shade and opacity.

        Called by ui.py's `reset_makeup()` (via `self.makeup.reset()`)
        when the user presses the Reset button. Brings the engine back
        to the same state it starts in on app launch.
        """

        self.set_shade(self.DEFAULT_SHADE)

        self.set_opacity(self.DEFAULT_OPACITY)

    # ------------------------------------------

    def get_available_shades(self):

        return list(self.colors.keys())