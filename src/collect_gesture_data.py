import csv
import os
import cv2

from hand_tracking import HandTracker


# Gesture labels
GESTURES = {
    0: "Open_Palm",
    1: "Fist",
    2: "Peace",
    3: "Thumbs_Up",
    4: "Pointing_Up",
    5: "OK"
}

OUTPUT_DIR = os.path.join(
    "src", "model", "keypoint_classifier"
)

OUTPUT_FILE = os.path.join(
    OUTPUT_DIR, "keypoint.csv"
)


def normalize_landmarks(landmarks):
    """
    Convert 21 hand landmarks into 63 normalized features.
    Coordinates are made relative to the wrist and scaled.
    """

    wrist = landmarks[0]

    relative = [
        [
            point[0] - wrist[0],
            point[1] - wrist[1],
            point[2] - wrist[2]
        ]
        for point in landmarks
    ]

    scale = max(
        max(abs(value) for point in relative for value in point),
        1e-6
    )

    normalized = [
        value / scale
        for point in relative
        for value in point
    ]

    return normalized


def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    tracker = HandTracker(max_hands=1)
    camera = cv2.VideoCapture(0)

    if not camera.isOpened():
        print("ERROR: Could not open webcam.")
        tracker.close()
        return

    selected_gesture = 0
    saved_count = {key: 0 for key in GESTURES}

    # Create CSV if it does not exist
    with open(OUTPUT_FILE, "a", newline="") as file:
        writer = csv.writer(file)

        print("Gesture data collection started.")
        print("Press 0-5 to select a gesture.")
        print("Press SPACE to save one sample.")
        print("Press Q to quit.")

        try:
            while True:
                success, frame = camera.read()

                if not success:
                    break

                frame = cv2.flip(frame, 1)

                frame, detected_hands = tracker.process_frame(frame)

                current_landmarks = None

                if detected_hands:
                    current_landmarks = detected_hands[0][
                        "normalized_landmarks"
                    ]

                cv2.putText(
                    frame,
                    f"Gesture: {selected_gesture} - "
                    f"{GESTURES[selected_gesture]}",
                    (10, 35),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.65,
                    (0, 255, 0),
                    2
                )

                cv2.putText(
                    frame,
                    f"Saved: {saved_count[selected_gesture]}",
                    (10, 70),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.65,
                    (0, 255, 0),
                    2
                )

                cv2.putText(
                    frame,
                    "SPACE: Save | 0-5: Select | Q: Quit",
                    (10, frame.shape[0] - 20),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.55,
                    (255, 255, 255),
                    2
                )

                cv2.imshow("Gesture Data Collection", frame)

                key = cv2.waitKey(1) & 0xFF

                if key == ord("q"):
                    break

                elif ord("0") <= key <= ord("5"):
                    selected_gesture = key - ord("0")

                elif key == 32:
                    if current_landmarks is not None:
                        features = normalize_landmarks(
                            current_landmarks
                        )

                        writer.writerow([
                            selected_gesture,
                            *features
                        ])

                        file.flush()

                        saved_count[selected_gesture] += 1

                        print(
                            f"Saved {GESTURES[selected_gesture]}: "
                            f"{saved_count[selected_gesture]}"
                        )

                    else:
                        print("No hand detected. Try again.")

        finally:
            camera.release()
            cv2.destroyAllWindows()
            tracker.close()

    print("Data collection finished.")
    print("Saved file:", OUTPUT_FILE)


if __name__ == "__main__":
    main()
