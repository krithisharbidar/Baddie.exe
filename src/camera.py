import cv2


class Camera:
    """
    Handles webcam operations.
    """

    def __init__(self, camera_index=0):
        self.cap = cv2.VideoCapture(camera_index)

        if not self.cap.isOpened():
            raise RuntimeError("Unable to open webcam.")

        # Better quality
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

    def read(self):
        """
        Reads a frame from the webcam.
        Returns None if capture fails.
        """

        success, frame = self.cap.read()

        if not success:
            return None

        # Mirror image
        frame = cv2.flip(frame, 1)

        return frame

    def is_open(self):
        return self.cap.isOpened()

    def width(self):
        return int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))

    def height(self):
        return int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    def fps(self):
        fps = self.cap.get(cv2.CAP_PROP_FPS)

        if fps <= 1:
            fps = 30

        return fps

    def release(self):
        if self.cap.isOpened():
            self.cap.release()