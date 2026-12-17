import cv2
from hand_tracking import HandTracker


def main():
    tracker = HandTracker(max_hands=2)

    camera = cv2.VideoCapture(0)

    if not camera.isOpened():
        print("ERROR: Could not open webcam.")
        tracker.close()
        return

    print("Hand tracking started.")
    print("Press Q to quit.")

    try:
        while True:
            success, frame = camera.read()

            if not success:
                print("Could not read webcam frame.")
                break

            # Mirror the webcam image
            frame = cv2.flip(frame, 1)

            # Detect hands
            frame, detected_hands = tracker.process_frame(frame)

            # Display number of detected hands
            cv2.putText(
                frame,
                f"Hands detected: {len(detected_hands)}",
                (10, 35),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.8,
                (0, 255, 0),
                2
            )

            cv2.imshow("Neuro? Hand Gesture Recognition", frame)

            if cv2.waitKey(1) & 0xFF == ord("q"):
                break

    finally:
        camera.release()
        cv2.destroyAllWindows()
        tracker.close()


if __name__ == "__main__":
    main()
