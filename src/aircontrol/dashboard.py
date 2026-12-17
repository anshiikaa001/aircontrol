import sys
import cv2
import pyautogui

from datetime import datetime

from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QHBoxLayout,
    QCheckBox,
    QListWidget,
    QFrame,
    QMessageBox
)

from PySide6.QtCore import (
    Qt,
    QTimer
)

from PySide6.QtGui import (
    QImage,
    QPixmap
)

from aircontrol.hand_tracker import HandTracker
from aircontrol.gesture_controller import GestureController

from config.settings import (
    APP_NAME,
    APP_VERSION,
    CAMERA_INDEX,
    CAMERA_WIDTH,
    CAMERA_HEIGHT,
    DASHBOARD_REFRESH_MS,
    MAX_LOG_ENTRIES
)


class AirControlDashboard(QMainWindow):

    def __init__(self):

        super().__init__()

        self.setWindowTitle(
            f"{APP_NAME} - AI Hand Gesture Controller"
        )

        self.setMinimumSize(1100, 720)
        self.resize(1350, 850)

        self.camera = None
        self.tracker = None
        self.controller = None

        self.timer = QTimer(self)

        self.timer.timeout.connect(
            self.update_frame
        )

        self.init_ui()

    def init_ui(self):

        central = QWidget()
        self.setCentralWidget(central)

        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(24, 20, 24, 20)
        main_layout.setSpacing(16)

        # ---------------------------------
        # HEADER
        # ---------------------------------

        header_layout = QHBoxLayout()

        title = QLabel("AIRCONTROL")
        title.setStyleSheet("""
            font-size: 28px;
            font-weight: bold;
            color: #67E8F9;
        """)

        subtitle = QLabel(
            "AI POWERED TOUCHLESS COMPUTER CONTROL"
        )

        subtitle.setStyleSheet("""
            font-size: 11px;
            color: #94A3B8;
            letter-spacing: 2px;
        """)

        header_layout.addWidget(title)
        header_layout.addStretch()
        header_layout.addWidget(subtitle)

        main_layout.addLayout(header_layout)

        # ---------------------------------
        # MAIN CONTENT
        # ---------------------------------

        content_layout = QHBoxLayout()
        content_layout.setSpacing(18)

        # Webcam section

        camera_panel = QFrame()
        camera_panel.setObjectName("panel")

        camera_layout = QVBoxLayout(camera_panel)

        camera_title = QLabel("LIVE HAND TRACKING")

        camera_title.setStyleSheet("""
            font-size: 16px;
            font-weight: bold;
            color: white;
        """)

        camera_layout.addWidget(camera_title)

        self.camera_view = QLabel(
            "CAMERA OFFLINE\n\n"
            "Press START CAMERA to begin"
        )

        self.camera_view.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        self.camera_view.setMinimumSize(650, 430)

        self.camera_view.setStyleSheet("""
            background-color: #080D18;
            border: 1px solid #263449;
            border-radius: 12px;
            color: #64748B;
            font-size: 18px;
        """)

        camera_layout.addWidget(self.camera_view)

        # Camera buttons

        button_layout = QHBoxLayout()

        self.start_button = QPushButton(
            "START CAMERA"
        )

        self.start_button.clicked.connect(
            self.start_camera
        )

        self.stop_button = QPushButton(
            "STOP CAMERA"
        )

        self.stop_button.clicked.connect(
            self.stop_camera
        )

        self.stop_button.setEnabled(False)

        button_layout.addWidget(self.start_button)
        button_layout.addWidget(self.stop_button)

        camera_layout.addLayout(button_layout)

        content_layout.addWidget(
            camera_panel,
            stretch=3
        )

        # ---------------------------------
        # RIGHT SIDEBAR
        # ---------------------------------

        sidebar = QVBoxLayout()
        sidebar.setSpacing(14)

        # System status

        status_panel = QFrame()
        status_panel.setObjectName("panel")

        status_layout = QVBoxLayout(status_panel)

        status_title = QLabel("SYSTEM STATUS")

        status_title.setStyleSheet("""
            font-size: 16px;
            font-weight: bold;
            color: white;
        """)

        status_layout.addWidget(status_title)

        self.camera_status = QLabel(
            "● Camera: Offline"
        )

        self.camera_status.setStyleSheet(
            "color: #F87171; font-size: 13px;"
        )

        status_layout.addWidget(self.camera_status)

        self.control_status = QLabel(
            "● Controls: Disabled"
        )

        self.control_status.setStyleSheet(
            "color: #FBBF24; font-size: 13px;"
        )

        status_layout.addWidget(self.control_status)

        self.gesture_status = QLabel(
            "Waiting for gesture..."
        )

        self.gesture_status.setWordWrap(True)

        self.gesture_status.setStyleSheet("""
            color: #67E8F9;
            font-size: 14px;
            font-weight: bold;
            padding: 10px;
            background: #111C2D;
            border-radius: 8px;
        """)

        status_layout.addWidget(self.gesture_status)

        sidebar.addWidget(status_panel)

        # Control settings

        controls_panel = QFrame()
        controls_panel.setObjectName("panel")

        controls_layout = QVBoxLayout(controls_panel)

        controls_title = QLabel("CONTROL SETTINGS")

        controls_title.setStyleSheet("""
            color: white;
            font-size: 15px;
            font-weight: bold;
        """)

        controls_layout.addWidget(controls_title)

        self.control_toggle = QCheckBox(
            "Enable mouse control"
        )

        self.control_toggle.setEnabled(False)

        self.control_toggle.stateChanged.connect(
            self.update_control_status
        )

        controls_layout.addWidget(
            self.control_toggle
        )

        safety_note = QLabel(
            "Mouse and keyboard actions are disabled "
            "until you explicitly enable control."
        )

        safety_note.setWordWrap(True)

        safety_note.setStyleSheet(
            "color: #94A3B8; font-size: 11px;"
        )

        controls_layout.addWidget(safety_note)

        sidebar.addWidget(controls_panel)

        # Gesture guide

        guide_panel = QFrame()
        guide_panel.setObjectName("panel")

        guide_layout = QVBoxLayout(guide_panel)

        guide_title = QLabel("GESTURE GUIDE")

        guide_title.setStyleSheet("""
            color: white;
            font-size: 15px;
            font-weight: bold;
        """)

        guide_layout.addWidget(guide_title)

        gestures = [
            "☝  Index finger - Move cursor",
            "🤏  Thumb + index - Left click",
            "✊  Hold pinch - Drag",
            "👌  Thumb + middle - Right click",
            "✌  Two fingers - Scroll"
        ]

        for gesture in gestures:

            label = QLabel(gesture)

            label.setStyleSheet("""
                color: #CBD5E1;
                font-size: 12px;
                padding: 5px;
            """)

            guide_layout.addWidget(label)

        sidebar.addWidget(guide_panel)

        # Activity log

        log_panel = QFrame()
        log_panel.setObjectName("panel")

        log_layout = QVBoxLayout(log_panel)

        log_title = QLabel("ACTIVITY LOG")

        log_title.setStyleSheet("""
            color: white;
            font-size: 15px;
            font-weight: bold;
        """)

        log_layout.addWidget(log_title)

        self.activity_log = QListWidget()

        self.activity_log.setMinimumHeight(110)

        log_layout.addWidget(self.activity_log)

        sidebar.addWidget(log_panel)

        content_layout.addLayout(
            sidebar,
            stretch=2
        )

        main_layout.addLayout(content_layout)

        # ---------------------------------
        # FOOTER
        # ---------------------------------

        footer = QLabel(
            f"AirControl v{APP_VERSION} | "
            "MediaPipe + OpenCV + PyAutoGUI"
        )

        footer.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        footer.setStyleSheet("""
            color: #64748B;
            font-size: 11px;
            padding: 8px;
        """)

        main_layout.addWidget(footer)

        # ---------------------------------
        # GLOBAL STYLING
        # ---------------------------------

        self.setStyleSheet("""
            QMainWindow {
                background-color: #0B1220;
            }

            QFrame#panel {
                background-color: #151F30;
                border: 1px solid #263449;
                border-radius: 12px;
            }

            QPushButton {
                background-color: #0891B2;
                color: white;
                border: none;
                padding: 12px;
                border-radius: 7px;
                font-weight: bold;
            }

            QPushButton:hover {
                background-color: #06B6D4;
            }

            QPushButton:disabled {
                background-color: #334155;
                color: #94A3B8;
            }

            QCheckBox {
                color: #E2E8F0;
                spacing: 8px;
            }

            QListWidget {
                background-color: #0B1220;
                color: #CBD5E1;
                border: 1px solid #263449;
                border-radius: 6px;
                font-size: 11px;
            }
        """)

    # -------------------------------------
    # CAMERA START
    # -------------------------------------

    def start_camera(self):

        self.camera = cv2.VideoCapture(
            CAMERA_INDEX,
            cv2.CAP_DSHOW
        )

        if not self.camera.isOpened():

            self.camera.release()

            self.camera = None

            QMessageBox.warning(
                self,
                "Camera Error",
                "Unable to access webcam. "
                "Check camera permissions."
            )

            return

        self.camera.set(
            cv2.CAP_PROP_FRAME_WIDTH,
            CAMERA_WIDTH
        )

        self.camera.set(
            cv2.CAP_PROP_FRAME_HEIGHT,
            CAMERA_HEIGHT
        )

        try:

            self.tracker = HandTracker()

            self.controller = GestureController()

        except Exception as error:

            self.camera.release()
            self.camera = None

            QMessageBox.critical(
                self,
                "Initialization Error",
                str(error)
            )

            return

        self.timer.start(
            DASHBOARD_REFRESH_MS
        )

        self.start_button.setEnabled(False)
        self.stop_button.setEnabled(True)

        self.control_toggle.setEnabled(True)
        self.control_toggle.setChecked(False)

        self.camera_status.setText(
            "● Camera: Online"
        )

        self.camera_status.setStyleSheet(
            "color: #4ADE80;"
        )

        self.add_log("Camera started")

    # -------------------------------------
    # CAMERA FRAME PROCESSING
    # -------------------------------------

    def update_frame(self):

        if self.camera is None:
            return

        success, frame = self.camera.read()

        if not success:
            self.stop_camera()
            return

        # Mirror the camera image.
        frame = cv2.flip(frame, 1)

        frame, hand_landmarks = (
            self.tracker.process_frame(frame)
        )

        enabled = self.control_toggle.isChecked()

        try:

            if hand_landmarks:

                status, action = (
                    self.controller.process_frame(
                        frame,
                        hand_landmarks,
                        enabled
                    )
                )

            else:

                self.controller.on_hand_lost()

                status = (
                    "No hand detected"
                    if enabled
                    else "Controls paused"
                )

                action = ""

            if action:
                self.add_log(action)

            self.gesture_status.setText(
                status
            )

        except pyautogui.FailSafeException:

            self.control_toggle.setChecked(False)

            self.controller.on_hand_lost()

            self.gesture_status.setText(
                "EMERGENCY STOP ACTIVATED"
            )

            self.add_log("Emergency stop activated")

        # Draw controller state on preview.

        state_text = (
            "CONTROL ACTIVE"
            if enabled
            else "PREVIEW MODE"
        )

        cv2.putText(
            frame,
            state_text,
            (20, 35),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            (0, 255, 0) if enabled else (0, 200, 255),
            2
        )

        self.show_frame(frame)

    # -------------------------------------
    # DISPLAY FRAME
    # -------------------------------------

    def show_frame(self, frame):

        rgb = cv2.cvtColor(
            frame,
            cv2.COLOR_BGR2RGB
        )

        height, width, channels = rgb.shape

        image = QImage(
            rgb.data,
            width,
            height,
            channels * width,
            QImage.Format.Format_RGB888
        ).copy()

        pixmap = QPixmap.fromImage(image)

        self.camera_view.setPixmap(
            pixmap.scaled(
                self.camera_view.size(),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation
            )
        )

    # -------------------------------------
    # CONTROL STATUS
    # -------------------------------------

    def update_control_status(self):

        if self.control_toggle.isChecked():

            self.control_status.setText(
                "● Controls: Active"
            )

            self.control_status.setStyleSheet(
                "color: #4ADE80;"
            )

            self.add_log("Mouse control enabled")

        else:

            self.control_status.setText(
                "● Controls: Disabled"
            )

            self.control_status.setStyleSheet(
                "color: #FBBF24;"
            )

            if self.controller:
                self.controller.on_hand_lost()

            self.add_log("Mouse control disabled")

    # -------------------------------------
    # ACTIVITY LOG
    # -------------------------------------

    def add_log(self, message):

        timestamp = datetime.now().strftime(
            "%H:%M:%S"
        )

        self.activity_log.insertItem(
            0,
            f"[{timestamp}] {message}"
        )

        while (
            self.activity_log.count()
            > MAX_LOG_ENTRIES
        ):

            self.activity_log.takeItem(
                self.activity_log.count() - 1
            )

    # -------------------------------------
    # CAMERA STOP
    # -------------------------------------

    def stop_camera(self):

        self.timer.stop()

        self.control_toggle.setChecked(False)
        self.control_toggle.setEnabled(False)

        if self.controller:

            try:
                self.controller.on_hand_lost()
            except pyautogui.FailSafeException:
                pass

            self.controller = None

        if self.camera:

            self.camera.release()
            self.camera = None

        if self.tracker:

            self.tracker.close()
            self.tracker = None

        self.camera_view.clear()

        self.camera_view.setText(
            "CAMERA OFFLINE\n\n"
            "Press START CAMERA to begin"
        )

        self.camera_status.setText(
            "● Camera: Offline"
        )

        self.camera_status.setStyleSheet(
            "color: #F87171;"
        )

        self.gesture_status.setText(
            "Waiting for gesture..."
        )

        self.start_button.setEnabled(True)
        self.stop_button.setEnabled(False)

        self.add_log("Camera stopped")

    # -------------------------------------
    # APPLICATION CLOSE
    # -------------------------------------

    def closeEvent(self, event):

        self.stop_camera()

        event.accept()


def launch_dashboard():

    app = QApplication(sys.argv)

    app.setApplicationName(APP_NAME)

    window = AirControlDashboard()

    window.show()

    sys.exit(app.exec())
