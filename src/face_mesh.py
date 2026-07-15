import cv2
import mediapipe as mp


class FaceMeshDetector:
    """
    MediaPipe Face Mesh wrapper.

    Responsible for:
    - Detecting face landmarks
    - Returning MediaPipe results
    - Drawing landmarks (optional)
    """

    def __init__(
        self,
        max_faces=1,
        refine_landmarks=True,
        detection_confidence=0.6,
        tracking_confidence=0.6,
    ):

        self.mp_face_mesh = mp.solutions.face_mesh
        self.mp_drawing = mp.solutions.drawing_utils
        self.mp_styles = mp.solutions.drawing_styles

        self.face_mesh = self.mp_face_mesh.FaceMesh(
            static_image_mode=False,
            max_num_faces=max_faces,
            refine_landmarks=refine_landmarks,
            min_detection_confidence=detection_confidence,
            min_tracking_confidence=tracking_confidence,
        )

    def detect(self, frame):
        """
        Detect face landmarks.

        Returns:
            MediaPipe FaceMesh results.
        """

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        rgb.flags.writeable = False

        results = self.face_mesh.process(rgb)

        rgb.flags.writeable = True

        return results

    def draw(self, frame, results):
        """
        Draw landmarks on the frame.
        Useful for debugging.
        """

        if not results.multi_face_landmarks:
            return frame

        for face_landmarks in results.multi_face_landmarks:

            self.mp_drawing.draw_landmarks(
                image=frame,
                landmark_list=face_landmarks,
                connections=self.mp_face_mesh.FACEMESH_TESSELATION,
                landmark_drawing_spec=None,
                connection_drawing_spec=self.mp_styles.get_default_face_mesh_tesselation_style(),
            )

        return frame

    def draw_contours(self, frame, results):
        """
        Draw only facial contours.
        Cleaner than full mesh.
        """

        if not results.multi_face_landmarks:
            return frame

        for face_landmarks in results.multi_face_landmarks:

            self.mp_drawing.draw_landmarks(
                image=frame,
                landmark_list=face_landmarks,
                connections=self.mp_face_mesh.FACEMESH_CONTOURS,
                landmark_drawing_spec=None,
                connection_drawing_spec=self.mp_styles.get_default_face_mesh_contours_style(),
            )

        return frame

    def close(self):
        """
        Release MediaPipe resources.
        """

        self.face_mesh.close()