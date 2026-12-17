
import time
import math
from pathlib import Path
from datetime import datetime

import pyautogui
import screen_brightness_control as sbc

from config.settings import (
    FRAME_MARGIN,
    CURSOR_SMOOTHING,
    PINCH_THRESHOLD,
    DRAG_HOLD_SECONDS,
    SCROLL_THRESHOLD,
    SCROLL_SENSITIVITY,
    RIGHT_CLICK_MAX_HOLD
)


class GestureController:

    def __init__(self):

        pyautogui.FAILSAFE = True
        pyautogui.PAUSE = 0.01

        self.screen_w, self.screen_h = pyautogui.size()

        self.prev_x = None
        self.prev_y = None

        self.left_pinching = False
        self.left_start_time = 0
        self.dragging = False

        self.right_pinching = False
        self.right_start_time = 0

        self.prev_scroll_y = None

        self.fist_was_detected = False
        self.open_palm_was_detected = False
        self.thumbs_up_was_detected = False

        self.peace_start_time = None
        self.peace_triggered = False
        self.PEACE_HOLD_SECONDS = 0.8

        # One-shot system gesture tracking
        self.gesture_states = {}

    # ------------------------------------
    # COMMON HELPERS
    # ------------------------------------

    @staticmethod
    def distance(point1, point2):

        return math.hypot(
            point1.x - point2.x,
            point1.y - point2.y
        )

    def trigger_once(self, name, detected, action, message):

        if not detected:
            self.gesture_states[name] = False
            return None

        if not self.gesture_states.get(name, False):

            self.gesture_states[name] = True

            try:
                action()
                return message, message

            except Exception as error:
                print(f"{message} failed: {error}")
                return "Action unavailable", str(error)

        return message + " - release hand", ""

    # ------------------------------------
    # MOUSE MOVEMENT
    # ------------------------------------

    def move_cursor(self, index_tip):

        x = index_tip.x
        y = index_tip.y

        margin = FRAME_MARGIN

        x = (x - margin) / (1 - 2 * margin)
        y = (y - margin) / (1 - 2 * margin)

        x = max(0, min(1, x))
        y = max(0, min(1, y))

        target_x = x * self.screen_w
        target_y = y * self.screen_h

        if self.prev_x is None:
            self.prev_x = target_x
            self.prev_y = target_y

        curr_x = (
            self.prev_x +
            (target_x - self.prev_x) * CURSOR_SMOOTHING
        )

        curr_y = (
            self.prev_y +
            (target_y - self.prev_y) * CURSOR_SMOOTHING
        )

        self.prev_x = curr_x
        self.prev_y = curr_y

        pyautogui.moveTo(int(curr_x), int(curr_y))

    # ------------------------------------
    # MOUSE BUTTON MANAGEMENT
    # ------------------------------------

    def release_buttons(self):

        if self.dragging:
            pyautogui.mouseUp(button="left")

        self.left_pinching = False
        self.dragging = False
        self.right_pinching = False

    def on_hand_lost(self):

        self.release_buttons()

        self.prev_scroll_y = None
        self.prev_x = None
        self.prev_y = None

        self.fist_was_detected = False
        self.open_palm_was_detected = False
        self.thumbs_up_was_detected = False

        self.peace_start_time = None
        self.peace_triggered = False

        self.gesture_states.clear()

    # ------------------------------------
    # DESKTOP CONTROL
    # ------------------------------------

    def close_window(self):
        pyautogui.hotkey("alt", "f4")

    def minimize_window(self):
        pyautogui.hotkey("win", "down")

    def maximize_window(self):
        pyautogui.hotkey("win", "up")

    def switch_application(self):
        pyautogui.hotkey("alt", "tab")

    def open_start_menu(self):
        pyautogui.press("win")

    # ------------------------------------
    # SYSTEM CONTROL
    # ------------------------------------

    def volume_up(self):
        pyautogui.press("volumeup")

    def volume_down(self):
        pyautogui.press("volumedown")

    def mute_volume(self):
        pyautogui.press("volumemute")

    def brightness_up(self):

        current = sbc.get_brightness(display=0)

        if isinstance(current, list):
            current = current[0]

        sbc.set_brightness(
            min(100, current + 10),
            display=0
        )

    def brightness_down(self):

        current = sbc.get_brightness(display=0)

        if isinstance(current, list):
            current = current[0]

        sbc.set_brightness(
            max(0, current - 10),
            display=0
        )

    def play_pause(self):
        pyautogui.press("playpause")

    def take_screenshot(self):

        folder = Path("screenshots")
        folder.mkdir(exist_ok=True)

        filename = (
            "AirControl_"
            + datetime.now().strftime("%Y%m%d_%H%M%S")
            + ".png"
        )

        filepath = folder / filename

        pyautogui.screenshot().save(str(filepath))

        print(f"Screenshot saved: {filepath}")

    # ------------------------------------
    # MAIN GESTURE PROCESSING
    # ------------------------------------

    def process_frame(self, frame, hand_landmarks, enabled):

        if not enabled:
            self.on_hand_lost()
            return "Controls paused", ""

        if hand_landmarks is None:
            self.on_hand_lost()
            return "Hand not detected", ""

        landmarks = hand_landmarks.landmark

        thumb_tip = landmarks[4]
        thumb_ip = landmarks[3]

        index_tip = landmarks[8]
        index_pip = landmarks[6]

        middle_tip = landmarks[12]
        middle_pip = landmarks[10]

        ring_tip = landmarks[16]
        ring_pip = landmarks[14]

        pinky_tip = landmarks[20]
        pinky_pip = landmarks[18]

        now = time.time()

        # ------------------------------------
        # FINGER DETECTION
        # ------------------------------------

        index_extended = index_tip.y < index_pip.y
        middle_extended = middle_tip.y < middle_pip.y
        ring_extended = ring_tip.y < ring_pip.y
        pinky_extended = pinky_tip.y < pinky_pip.y

        ring_folded = not ring_extended
        pinky_folded = not pinky_extended

        palm_width = max(
            self.distance(landmarks[5], landmarks[17]),
            0.001
        )

        thumb_extended = (
            self.distance(thumb_tip, landmarks[5])
            / palm_width > 0.8
        )

        thumb_folded = not thumb_extended

        thumb_index_distance = (
            self.distance(thumb_tip, index_tip) / palm_width
        )

        thumb_middle_distance = (
            self.distance(thumb_tip, middle_tip) / palm_width
        )

        thumb_ring_distance = (
            self.distance(thumb_tip, ring_tip) / palm_width
        )

        thumb_pinky_distance = (
            self.distance(thumb_tip, pinky_tip) / palm_width
        )

        left_pinch = thumb_index_distance < PINCH_THRESHOLD
        right_pinch = thumb_middle_distance < PINCH_THRESHOLD

        # ------------------------------------
        # 1. CLOSE WINDOW: FIST
        # ------------------------------------

        fist = (
            not index_extended
            and not middle_extended
            and ring_folded
            and pinky_folded
            and not left_pinch
            and not right_pinch
        )

        if fist:

            if not self.fist_was_detected:
                self.fist_was_detected = True
                self.release_buttons()
                self.close_window()
                return "Close window", "Alt + F4"

            return "Fist detected", ""

        self.fist_was_detected = False

        # ------------------------------------
        # 2. MAXIMIZE: OPEN PALM
        # ------------------------------------

        open_palm = (
            index_extended
            and middle_extended
            and ring_extended
            and pinky_extended
            and thumb_extended
        )

        if open_palm:

            if not self.open_palm_was_detected:
                self.open_palm_was_detected = True
                self.release_buttons()
                self.maximize_window()
                return "Maximize window", "Win + Up"

            return "Open palm detected", ""

        self.open_palm_was_detected = False

        # ------------------------------------
        # 3. SWITCH APPLICATION: THUMBS UP
        # ------------------------------------

        thumbs_up = (
            thumb_tip.y < thumb_ip.y
            and not index_extended
            and not middle_extended
            and not ring_extended
            and not pinky_extended
        )

        if thumbs_up:

            if not self.thumbs_up_was_detected:
                self.thumbs_up_was_detected = True
                self.release_buttons()
                self.switch_application()
                return "Switch application", "Alt + Tab"

            return "Thumbs up detected", ""

        self.thumbs_up_was_detected = False

        # ------------------------------------
        # 4. MINIMIZE: PEACE SIGN HELD
        # ------------------------------------

        peace = (
            index_extended
            and middle_extended
            and ring_folded
            and pinky_folded
            and not left_pinch
            and not right_pinch
        )

        if peace:

            if self.peace_start_time is None:
                self.peace_start_time = now

            elif (
                not self.peace_triggered
                and now - self.peace_start_time
                >= self.PEACE_HOLD_SECONDS
            ):

                self.peace_triggered = True
                self.minimize_window()
                return "Minimize window", "Win + Down"

        else:
            self.peace_start_time = None
            self.peace_triggered = False

        # ------------------------------------
        # 5. VOLUME UP: FOUR FINGERS
        # ------------------------------------

        volume_up_gesture = (
            index_extended
            and middle_extended
            and ring_extended
            and pinky_extended
            and thumb_folded
        )

        result = self.trigger_once(
            "volume_up",
            volume_up_gesture,
            self.volume_up,
            "Volume up"
        )

        if result:
            return result

        # ------------------------------------
        # 6. VOLUME DOWN: THREE FINGERS
        # ------------------------------------

        volume_down_gesture = (
            index_extended
            and middle_extended
            and ring_extended
            and pinky_folded
            and thumb_folded
        )

        result = self.trigger_once(
            "volume_down",
            volume_down_gesture,
            self.volume_down,
            "Volume down"
        )

        if result:
            return result

        # ------------------------------------
        # 7. MUTE: PINKY ONLY
        # ------------------------------------

        mute_gesture = (
            not index_extended
            and not middle_extended
            and not ring_extended
            and pinky_extended
        )

        result = self.trigger_once(
            "mute",
            mute_gesture,
            self.mute_volume,
            "Mute / unmute"
        )

        if result:
            return result

        # ------------------------------------
        # 8. BRIGHTNESS UP: THUMB + PINKY
        # ------------------------------------

        brightness_up_gesture = (
            thumb_pinky_distance < PINCH_THRESHOLD
            and not left_pinch
            and not right_pinch
        )

        result = self.trigger_once(
            "brightness_up",
            brightness_up_gesture,
            self.brightness_up,
            "Brightness up"
        )

        if result:
            return result

        # ------------------------------------
        # 9. BRIGHTNESS DOWN: THUMB + RING
        # ------------------------------------

        brightness_down_gesture = (
            thumb_ring_distance < PINCH_THRESHOLD
            and not left_pinch
            and not right_pinch
        )

        result = self.trigger_once(
            "brightness_down",
            brightness_down_gesture,
            self.brightness_down,
            "Brightness down"
        )

        if result:
            return result

        # ------------------------------------
        # 10. SCREENSHOT: ROCK SIGN
        # ------------------------------------

        screenshot_gesture = (
            index_extended
            and not middle_extended
            and not ring_extended
            and pinky_extended
        )

        result = self.trigger_once(
            "screenshot",
            screenshot_gesture,
            self.take_screenshot,
            "Screenshot captured"
        )

        if result:
            return result

        # ------------------------------------
        # 11. PLAY / PAUSE: FINGERS CROSSED
        # ------------------------------------

        crossed_fingers = (
            index_extended
            and middle_extended
            and self.distance(index_tip, middle_tip)
            / palm_width < 0.20
            and ring_folded
            and pinky_folded
        )

        result = self.trigger_once(
            "play_pause",
            crossed_fingers,
            self.play_pause,
            "Play / pause"
        )

        if result:
            return result

        # ------------------------------------
        # 12. LEFT CLICK AND DRAG
        # ------------------------------------

        if left_pinch:

            self.move_cursor(index_tip)

            if not self.left_pinching:
                self.left_pinching = True
                self.left_start_time = now
                self.dragging = False

            elif (
                not self.dragging
                and now - self.left_start_time
                >= DRAG_HOLD_SECONDS
            ):

                pyautogui.mouseDown(button="left")
                self.dragging = True

                return "Dragging", "Drag started"

            return "Left pinch detected", ""

        elif self.left_pinching:

            if self.dragging:
                pyautogui.mouseUp(button="left")
                self.dragging = False
                self.left_pinching = False
                return "Drag released", "Drag completed"

            pyautogui.click(button="left")
            self.left_pinching = False

            return "Left click", "Left click"

        # ------------------------------------
        # 13. RIGHT CLICK
        # ------------------------------------

        if right_pinch:

            if not self.right_pinching:
                self.right_pinching = True
                self.right_start_time = now

            return "Right pinch detected", ""

        elif self.right_pinching:

            duration = now - self.right_start_time
            self.right_pinching = False

            if duration <= RIGHT_CLICK_MAX_HOLD:
                pyautogui.click(button="right")
                return "Right click", "Right click"

        # ------------------------------------
        # 14. SCROLL
        # ------------------------------------

        scroll_gesture = (
            index_extended
            and middle_extended
            and ring_folded
            and pinky_folded
        )

        if scroll_gesture:

            current_y = (
                index_tip.y + middle_tip.y
            ) / 2

            if self.prev_scroll_y is not None:

                delta = current_y - self.prev_scroll_y

                if abs(delta) > SCROLL_THRESHOLD:

                    amount = int(
                        -delta * SCROLL_SENSITIVITY
                    )

                    if amount:
                        pyautogui.scroll(amount)
                        self.prev_scroll_y = current_y

                        return "Scrolling", "Scroll"

            self.prev_scroll_y = current_y

            return "Scroll mode", ""

        self.prev_scroll_y = None

        # ------------------------------------
        # 15. NORMAL MOUSE MOVEMENT
        # ------------------------------------

        if index_extended:
            self.move_cursor(index_tip)
            return "Moving cursor", ""

        return "Hand detected - waiting for gesture", ""
