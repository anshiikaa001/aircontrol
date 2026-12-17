import cv2
import mediapipe as mp
import pyautogui
import numpy as np
import time
import speech_recognition as sr
import os
import webbrowser

# ---------------- SETTINGS ----------------
pyautogui.FAILSAFE = False

CLICK_DELAY = 0.8
prev_x, prev_y = 0, 0
click_time = 0

# ---------------- MEDIAPIPE ----------------
mp_hands = mp.solutions.hands
mp_draw = mp.solutions.drawing_utils
hands = mp_hands.Hands(max_num_hands=1, min_detection_confidence=0.7)

# ---------------- SCREEN ----------------
screen_w, screen_h = pyautogui.size()

# ---------------- VOICE FUNCTIONS ----------------
def listen_command():
    r = sr.Recognizer()
    with sr.Microphone() as source:
        print("🎤 Listening...")
        audio = r.listen(source)

    try:
        command = r.recognize_google(audio).lower()
        print("You said:", command)
        return command
    except:
        return ""

def execute_command(command):
    if "open chrome" in command:
        os.system("start chrome")

    elif "open notepad" in command:
        os.system("notepad")

    elif "open youtube" in command:
        webbrowser.open("https://www.youtube.com")

# ---------------- CAMERA ----------------
cap = cv2.VideoCapture(0)

while True:
    success, img = cap.read()
    if not success:
        break

    img = cv2.flip(img, 1)
    imgRGB = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    results = hands.process(imgRGB)

    if results.multi_hand_landmarks:
        for handLms in results.multi_hand_landmarks:

            mp_draw.draw_landmarks(img, handLms, mp_hands.HAND_CONNECTIONS)

            h, w, _ = img.shape
            lm_list = []

            for lm in handLms.landmark:
                cx, cy = int(lm.x * w), int(lm.y * h)
                lm_list.append((cx, cy))

            # ---------------- MOUSE MOVE ----------------
            x, y = lm_list[8]

            screen_x = np.interp(x, [0, w], [0, screen_w])
            screen_y = np.interp(y, [0, h], [0, screen_h])

            # Smooth movement
            curr_x = prev_x + (screen_x - prev_x) / 5
            curr_y = prev_y + (screen_y - prev_y) / 5

            pyautogui.moveTo(curr_x, curr_y)
            prev_x, prev_y = curr_x, curr_y

            # ---------------- CLICK (PINCH) ----------------
            x1, y1 = lm_list[4]  # thumb
            x2, y2 = lm_list[8]  # index

            distance = np.hypot(x2 - x1, y2 - y1)

            if distance < 30 and time.time() - click_time > CLICK_DELAY:
                pyautogui.click()
                click_time = time.time()
                cv2.putText(img, "CLICK", (10, 100),
                            cv2.FONT_HERSHEY_SIMPLEX, 1, (0,255,255), 2)

            # ---------------- VISUAL ----------------
            cv2.circle(img, (x, y), 10, (255,0,255), cv2.FILLED)

    # ---------------- VOICE TRIGGER ----------------
    key = cv2.waitKey(1) & 0xFF

    if key == ord('v'):
        cmd = listen_command()
        execute_command(cmd)

    elif key == ord('q'):
        break

    cv2.imshow("AI Gesture + Voice Control", img)

cap.release()
cv2.destroyAllWindows()