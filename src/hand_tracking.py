import cv2
import mediapipe as mp


class HandTracker:
    def __init__(
        self,
        max_hands=2,
        detection_confidence=0.7,
        tracking_confidence=0.7
    ):
        self.mp_hands = mp.solutions.hands
        self.mp_drawing = mp.solutions.drawing_utils

        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=max_hands,
            min_detection_confidence=detection_confidence,
            min_tracking_confidence=tracking_confidence
        )

    def process_frame(self, frame):
        """
        Detect hands and return:
        - Annotated frame
        - List of detected hand information
        """

        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.hands.process(rgb_frame)

        detected_hands = []

        if results.multi_hand_landmarks:
            for index, hand_landmarks in enumerate(
                results.multi_hand_landmarks
            ):
                # Draw 21 landmarks and hand connections
                self.mp_drawing.draw_landmarks(
                    frame,
                    hand_landmarks,
                    self.mp_hands.HAND_CONNECTIONS
                )

                height, width, _ = frame.shape

                # Normalized landmark coordinates (0 to 1)
                normalized_landmarks = []

                # Pixel landmark coordinates
                pixel_landmarks = []

                for landmark in hand_landmarks.landmark:
                    normalized_landmarks.append([
                        landmark.x,
                        landmark.y,
                        landmark.z
                    ])

                    pixel_x = int(landmark.x * width)
                    pixel_y = int(landmark.y * height)

                    pixel_landmarks.append([
                        pixel_x,
                        pixel_y
                    ])

                # Identify left or right hand
                handedness = "Unknown"

                if results.multi_handedness:
                    handedness = (
                        results.multi_handedness[index]
                        .classification[0].label
                    )

                detected_hands.append({
                    "handedness": handedness,
                    "normalized_landmarks": normalized_landmarks,
                    "pixel_landmarks": pixel_landmarks
                })

                # Display hand label
                wrist_x, wrist_y = pixel_landmarks[0]

                cv2.putText(
                    frame,
                    handedness,
                    (wrist_x, wrist_y - 15),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7,
                    (0, 255, 0),
                    2
                )

        return frame, detected_hands

    def close(self):
        self.hands.close()
