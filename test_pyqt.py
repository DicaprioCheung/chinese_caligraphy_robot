import sys
import json
import threading
import time
import numpy as np
import serial
import serial.tools.list_ports
import tensorflow as tf
import cv2
from datetime import datetime
from PyQt5.QtCore import Qt
from PyQt5 import QtWidgets, QtGui, QtCore
from PyQt5.QtWidgets import QLabel, QPushButton, QVBoxLayout, QHBoxLayout, QGridLayout, QFrame, QLineEdit, QShortcut
from PyQt5.QtGui import QImage, QPixmap, QKeySequence, QKeyEvent
from PyQt5.QtCore import QTimer
from matplotlib.figure import Figure
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas

# Load the trained model
model = tf.keras.models.load_model('best_model.h5')
class_labels = ['maobi_off_paper', 'maobi_on_paper', 'no_maobi']
class_label = 'no_maobi'

# Initialize global variables
take_picture = False
end_program = False
is_emergency = False
x, y, z, angle, claw, paper_height = 277.51, -13.75, 276.58, 90, 250, 55
mode = "manual"
characters = '大吉大利'

# Create the main application class
class CalligraphyRobotApp(QtWidgets.QWidget):
    def __init__(self):
        super().__init__()

        # Setup UI
        self.setWindowTitle("Chinese Calligraphy Robot")
        self.setGeometry(100, 100, 2400, 1500)

        self.layout = QGridLayout()
        self.setLayout(self.layout)

        # Camera feed display
        self.camera_feed = QLabel(self)
        self.camera_feed.setFixedSize(640, 480)
        self.layout.addWidget(self.camera_feed, 0, 0)

        # Control panel
        self.control_panel = QFrame(self)
        self.layout.addWidget(self.control_panel, 0, 1)
        self.control_layout = QVBoxLayout(self.control_panel)

        # Add buttons and labels
        self.mode_label = QLabel(f"Mode: {mode}", self)
        self.control_layout.addWidget(self.mode_label)

        self.emergency_button = QPushButton("Emergency", self)
        self.emergency_button.clicked.connect(self.trigger_emergency)
        self.control_layout.addWidget(self.emergency_button)

        self.reset_button = QPushButton("Reset Emergency", self)
        self.reset_button.clicked.connect(self.reset_emergency)
        self.control_layout.addWidget(self.reset_button)

        # XYZ control buttons
        self.holding_timers = {}
        self.button_actions = {
            'x': {'plus': 1, 'minus': -1},
            'y': {'plus': 1, 'minus': -1},
            'z': {'plus': 1, 'minus': -1},
            'angle': {'plus': 0.3, 'minus': -0.3},
            'claw': {'plus': 0.5, 'minus': -0.5},
            'paper_height': {'plus': 1, 'minus': -1}
        }
        self.create_control_buttons()

        # Character input
        self.characters_input = QLineEdit(self)
        self.control_layout.addWidget(self.characters_input)

        self.enter_button = QPushButton("Enter Characters", self)
        self.enter_button.clicked.connect(self.update_characters)
        self.control_layout.addWidget(self.enter_button)

        # 3D Plotting Setup
        self.figure = Figure()
        self.canvas = FigureCanvas(self.figure)
        self.layout.addWidget(self.canvas, 1, 0, 1, 2)

        self.ax = self.figure.add_subplot(111, projection='3d')
        self.ax.set_xlim(-300, 300)
        self.ax.set_ylim(-300, 300)
        self.ax.set_zlim(0, 500)
        self.ax.set_xlabel('X')
        self.ax.set_ylabel('Y')
        self.ax.set_zlabel('Z')

        # Start camera feed
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_camera_feed)
        self.timer.start(20)

        # For 3D plotting
        self.trajectory = []

    def create_control_buttons(self):
        for axis in self.button_actions.keys():
            # Create Plus Button
            plus_button = QPushButton(f"{axis.capitalize()}+", self)
            plus_button.pressed.connect(lambda: self.start_holding(axis, 1))
            plus_button.released.connect(lambda: self.stop_holding(axis))
            self.control_layout.addWidget(plus_button)

            # Create Minus Button
            minus_button = QPushButton(f"{axis.capitalize()}-", self)
            minus_button.pressed.connect(lambda: self.start_holding(axis, -1))
            minus_button.released.connect(lambda: self.stop_holding(axis))
            self.control_layout.addWidget(minus_button)

    def start_holding(self, axis, delta):
        if axis not in self.holding_timers:
            self.holding_timers[axis] = QTimer()
            self.holding_timers[axis].timeout.connect(lambda: self.update_position(axis, delta))
            self.holding_timers[axis].start(20)  # Update every 20ms

    def stop_holding(self, axis):
        if axis in self.holding_timers:
            self.holding_timers[axis].stop()
            self.holding_timers[axis].deleteLater()
            del self.holding_timers[axis]

    def update_position(self, axis, delta):
        global x, y, z, angle, claw, paper_height
        if axis == 'x':
            x += delta
        elif axis == 'y':
            y += delta
        elif axis == 'z':
            z += delta
        elif axis == 'angle':
            angle += delta
        elif axis == 'claw':
            claw += delta
        elif axis == 'paper_height':
            paper_height += delta

        self.update_plot()  # Update the 3D plot with new position

    def update_plot(self):
        self.trajectory.append((x, y, z))
        self.ax.clear()
        self.ax.set_xlim(-300, 300)
        self.ax.set_ylim(-300, 300)
        self.ax.set_zlim(0, 500)
        self.ax.set_xlabel('X')
        self.ax.set_ylabel('Y')
        self.ax.set_zlabel('Z')

        if self.trajectory:
            xs, ys, zs = zip(*self.trajectory)
            self.ax.plot(xs, ys, zs, label='Trajectory', color='b')
            self.ax.scatter(xs[-1], ys[-1], zs[-1], color='r')  # Current point

        self.canvas.draw()

    def update_characters(self):
        global characters
        characters = self.characters_input.text()

    def trigger_emergency(self):
        global is_emergency
        is_emergency = True

    def reset_emergency(self):
        global is_emergency
        is_emergency = False

    def update_camera_feed(self):
        global take_picture, end_program, class_label
        # Capture from camera
        cap = cv2.VideoCapture(0)
        ret, frame = cap.read()
        if ret:
            if take_picture:
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                cv2.imwrite(f'image/capture_{timestamp}.jpg', frame)
                take_picture = False

            # Process frame for prediction
            img = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            img = cv2.resize(img, (480, 480))
            img = img / 255.0
            img = np.expand_dims(img, axis=-1)
            img = np.expand_dims(img, axis=0)

            predictions = model.predict(img)
            class_index = np.argmax(predictions[0])
            class_label = class_labels[class_index]

            # Display the label on the frame
            cv2.putText(frame, f'Class: {class_label}', (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)

            # Convert to Qt format and display
            frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            h, w, ch = frame.shape
            bytes_per_line = ch * w
            qImg = QImage(frame.data, w, h, bytes_per_line, QImage.Format_RGB888)
            self.camera_feed.setPixmap(QPixmap.fromImage(qImg))

        cap.release()

def main():
    app = QtWidgets.QApplication(sys.argv)
    window = CalligraphyRobotApp()
    window.show()
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()