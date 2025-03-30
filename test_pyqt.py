import json
import keyboard
import threading
import time
import numpy as np
import serial
import serial.tools.list_ports
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
from matplotlib.animation import FuncAnimation
import traceback
import cv2
import tensorflow as tf
from PIL import Image
import os
from datetime import datetime
from PyQt5 import QtWidgets, QtGui, QtCore
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas


# Ensure the 'image' directory exists
if not os.path.exists('image'):
    os.makedirs('image')

take_picture = False  # Global flag to signal taking a picture

# Load the trained model
model = tf.keras.models.load_model('best_model.h5')

# Class labels
class_labels = ['maobi_off_paper', 'maobi_on_paper', 'no_maobi']
class_label = 'no_maobi'

end_program = False
is_emergency = False

mode = "manual"
mode_init_do_once = False
characters = '大吉大利'

x = 277.5104065
y = -13.75
z = 276.5822754
angle = 90
claw = 250

paper_height = 55
PEN_LIFT_VELOCITY = 200
PEN_SPEED = 0.5


def output_json():
    global x, y, z, angle, claw, is_emergency, end_program

    ports = serial.tools.list_ports.comports()
    for port in ports:
        print(port.device)

    no_serial_connection = False
    if len(ports) == 0:
        print('Error, no Serial port found')
        no_serial_connection = True
    else:
        try:
            ser = serial.Serial("COM4", 115200)  # Change "COM4" to your actual port
        except:
            print('Error, cannot connect to Serial port')
            no_serial_connection = True

    while True:
        if end_program:
            break

        if claw > 280:
            claw = 280
        if claw < 160:
            claw = 160

        if is_emergency:
            data = json.dumps({"T": 0})
        else:
            data = json.dumps({
                "T": 2,
                "P1": x,
                "P2": y,
                "P3": z,
                "P4": angle,
                "P5": claw,
                "S1": 10,
                "S5": 200
            })

        if not no_serial_connection:
            ser.write(data.encode())
        time.sleep(0.02)

    print("Output JSON thread terminated.")


def update_mode(new_mode):
    global mode, mode_init_do_once
    mode = new_mode
    mode_init_do_once = True


def update_characters(new_characters):
    if mode == "character_test" or mode == "words_test":
        return
    global characters
    characters = new_characters


def keyboard_input():
    global x, y, z, paper_height, angle, claw, is_emergency, end_program, take_picture
    try:
        while True:
            if keyboard.is_pressed(' '):
                is_emergency = True
                update_mode("manual")
            if keyboard.is_pressed('\b'):
                is_emergency = False

            if keyboard.is_pressed('esc'):
                end_program = True
                break

            if keyboard.is_pressed('1'):
                update_mode("manual")
            if keyboard.is_pressed('2'):
                update_mode("hermite_test")
            if keyboard.is_pressed('3'):
                update_mode("character_test")
            if keyboard.is_pressed('4'):
                update_mode("words_test")
            if keyboard.is_pressed('5'):
                update_mode("paper_height_calibration")

            if keyboard.is_pressed('p'):
                take_picture = True  # Signal to take a picture

            if keyboard.is_pressed('w'):
                update_mode("manual")
                x += 1
            if keyboard.is_pressed('s'):
                update_mode("manual")
                x -= 1
            if keyboard.is_pressed('a'):
                update_mode("manual")
                y += 1
            if keyboard.is_pressed('d'):
                update_mode("manual")
                y -= 1
            if keyboard.is_pressed('r'):
                update_mode("manual")
                z += 1
            if keyboard.is_pressed('f'):
                update_mode("manual")
                z -= 1
            if keyboard.is_pressed('t'):
                update_mode("manual")
                angle += 0.3
            if keyboard.is_pressed('g'):
                update_mode("manual")
                angle -= 0.3
            if keyboard.is_pressed('y'):
                update_mode("manual")
                claw += 0.5
            if keyboard.is_pressed('h'):
                update_mode("manual")
                claw -= 0.5

            time.sleep(0.02)

        print("Keyboard input thread terminated.")
    except Exception as e:
        print(e)
        traceback.print_exc()
        is_emergency = True
        end_program = True


def main_control_thread():
    global x, y, z, paper_height, angle, claw, is_emergency, end_program, mode, mode_init_do_once, characters, class_label

    try:
        p0 = [x, y, z]
        v0 = [100, 0, 0]
        p1 = [250, 0, 250]
        v1 = [0, 100, 0]
        t = 0

        graphics_data = None
        with open('graphics.txt', 'r', encoding='utf-8') as file:
            graphics_data = [json.loads(line) for line in file]

        strokes = None
        stroke_index = 0
        median_index = 0
        character_index = 0

        character = '大'
        char_x = 250
        char_y = 0

        # all inputs are 3d 
        def hermite_curve(p0, v0, p1, v1, t):
            t = np.array(t).reshape(-1, 1)  # Ensure t is a numpy array and reshape to (n, 1)
            h00 = 2 * t**3 - 3 * t**2 + 1
            h10 = t**3 - 2 * t**2 + t
            h01 = -2 * t**3 + 3 * t**2
            h11 = t**3 - t**2

            p0, p1, v0, v1 = map(np.array, (p0, p1, v0, v1))  # Ensure points and tangents are numpy arrays
            p0 = p0.reshape(1, 3)
            p1 = p1.reshape(1, 3)
            v0 = v0.reshape(1, 3)
            v1 = v1.reshape(1, 3)

            curve = h00 * p0 + h10 * v0 + h01 * p1 + h11 * v1
            return curve

        def find_strokes(character, graphics_data, char_x, char_y):
            """Find the strokes for the given character in the graphics data."""
            for entry in graphics_data:
                if entry['character'] == character:
                    strokes = [[[100-(float(point[0])/1024*100) + char_x, 
                                        float(point[1] + 124)/1024*100 + char_y
                                        ] for point in stroke] for stroke in entry['medians']]
                    return strokes
            return None

        def hermite_curve_init(_p0=None, _v0=[100, 0, 0], _p1=[250, 0, 250], _v1=[0, 100, 0]):
            global x, y, z
            nonlocal t, p0, v0, p1, v1
            t = 0
            if _p0 is None:
                p0 = [x, y, z]  # Use global x, y, z for _p0 by default
            else:
                p0 = _p0
            v0 = _v0
            p1 = _p1
            v1 = _v1
        
        # return True if the curve is finished
        def hermite_curve_run():
            global x, y, z
            nonlocal t, p0, v0, p1, v1
            temp = hermite_curve(p0, v0, p1, v1, t)
            x = temp[0][0]
            y = temp[0][1]
            z = temp[0][2]
            
            # TODO: calculate real curve_length
            curve_length = np.sqrt((p1[0] - p0[0]) ** 2 + (p1[1] - p0[1]) ** 2 + (p1[2] - p0[2]) ** 2)
            if t < 1:
                t = t +  PEN_SPEED / curve_length
                if t >= 1:
                    t = 1
                return False
            else:
                t = 1
                return True

        def character_init(_character, _char_x, _char_y):
            nonlocal strokes, stroke_index, median_index, graphics_data
            strokes = find_strokes(_character, graphics_data, _char_x, _char_y)
            print(strokes)
            if strokes is None:
                print(f"Character '{_character}' not found in graphics data.")
                return False

            stroke_index = 0
            median_index = 0

            hermite_curve_init(
                [x, y, z],
                [0, 0, PEN_LIFT_VELOCITY],
                [strokes[stroke_index][median_index][0], strokes[stroke_index][median_index][1], paper_height],
                [0, 0, -PEN_LIFT_VELOCITY]
            )
            return True
        
        # return True if the character is finished
        def character_run():
            nonlocal strokes, stroke_index, median_index
            if hermite_curve_run():
                median_index += 1
                if median_index >= len(strokes[stroke_index]):
                    median_index = 0
                    stroke_index += 1
                    if stroke_index >= len(strokes):
                        # if finish writing this character:
                        return True
                    else:
                        # lift up and go to next stroke
                        hermite_curve_init(
                            [x, y, z],
                            [0, 0, PEN_LIFT_VELOCITY],
                            [strokes[stroke_index][median_index][0], strokes[stroke_index][median_index][1], paper_height],
                            [0, 0, -PEN_LIFT_VELOCITY]
                        )
                else:
                    # go to next point in the stroke
                    hermite_curve_init(
                        [strokes[stroke_index][median_index - 1][0], strokes[stroke_index][median_index - 1][1], paper_height],
                        [strokes[stroke_index][median_index][0] - strokes[stroke_index][max(median_index - 2, 0)][0], strokes[stroke_index][median_index][1] - strokes[stroke_index][max(median_index - 2, 0)][1], 0],
                        [strokes[stroke_index][median_index][0], strokes[stroke_index][median_index][1], paper_height],
                        [strokes[stroke_index][min(median_index + 1, len(strokes[stroke_index]) - 1)][0] - strokes[stroke_index][median_index - 1][0], strokes[stroke_index][min(median_index + 1, len(strokes[stroke_index]) - 1)][1] - strokes[stroke_index][median_index - 1][1], 0]
                    )
            return False

        while True:
            if end_program:
                break

            if mode == "manual":
                mode_init_do_once = False
            elif mode == "hermite_test":
                if mode_init_do_once:
                    mode_init_do_once = False
                    hermite_curve_init()

                if hermite_curve_run():  # if the curve is finished
                    update_mode("manual")
            elif mode == "character_test":
                if mode_init_do_once:
                    mode_init_do_once = False
                    if not character_init(character, char_x, char_y):
                        update_mode("manual")
                        time.sleep(0.02)
                        continue

                if character_run():  # if the character is finished
                    # final lift up the pen from paper
                    mode = "hermite_test"
                    hermite_curve_init(
                        [x, y, z],
                        [0, 0, 250],
                        [x, y, paper_height + 50],
                        [0, 0, 0]
                    )
                    time.sleep(0.02)
                    continue
            elif mode == "words_test":
                if mode_init_do_once:
                    mode_init_do_once = False
                    character_index = 0
                    character = characters[character_index]

                    char_x = 250
                    char_y = 50

                    if not character_init(character, char_x, char_y):
                        update_mode("manual")
                        time.sleep(0.02)
                        continue

                if character_run():  # if the character is finished
                    character_index += 1  # go to next character
                    if character_index >= len(characters):  # if finish writing all characters
                        # final lift up the pen from paper
                        mode = "hermite_test"
                        hermite_curve_init(
                            [x, y, z],
                            [0, 0, 250],
                            [x, y, paper_height + 50],
                            [0, 0, 0]
                        )
                        time.sleep(0.02)
                        continue

                    character = characters[character_index]
                    char_x = 250
                    char_y -= 80

                    if not character_init(character, char_x, char_y):
                        update_mode("manual")
                        time.sleep(0.02)
                        continue
            elif mode == "paper_height_calibration":
                if mode_init_do_once:
                    mode_init_do_once = False
                    calibration_stage = 0
                    hermite_curve_init()

                if calibration_stage == 0:
                    if hermite_curve_run():
                        calibration_stage = 1
                elif calibration_stage == 1:
                    if z > 100:
                        z -= 1
                    elif z > 50:
                        z -= 0.5
                    else:
                        z -= 0.3

                    if class_label == 'maobi_on_paper':
                        calibration_stage = 2

                    if z <= 20:
                        z = 20
                        update_mode("manual")
                elif calibration_stage == 2:
                    z += 0.1
                    if class_label != 'maobi_on_paper':
                        paper_height = z
                        update_mode("manual")

                    if z >= 100:
                        z = 100
                        update_mode("manual")

            time.sleep(0.02)

        print("Main control thread terminated.")

    except Exception as e:
        print(e)
        traceback.print_exc()
        is_emergency = True
        end_program = True


def update_camera_feed(window):
    global end_program, class_label, take_picture

    # Start capturing from the USB camera
    cap = cv2.VideoCapture(0)
    while True:
        if end_program:
            break

        if not cap.isOpened():
            print("Error: Could not open USB camera.")
            cap = cv2.VideoCapture(0)
            continue

        ret, frame = cap.read()
        if not ret:
            print("Error: Could not read frame.")
            continue

        # Save the image if the 'p' key was pressed
        if take_picture:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f'image/capture_{timestamp}.jpg'
            cv2.imwrite(filename, frame)  # Save the current frame
            print(f"Image saved: {filename}")
            take_picture = False  # Reset the flag

        # Preprocess the image
        img = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)  # Convert to grayscale
        img = cv2.resize(img, (320, 240))  # Resize to match model input shape
        img = cv2.equalizeHist(img)  # Apply auto-contrast via histogram equalization
        img = img / 255.0  # Rescale pixel values
        img = np.expand_dims(img, axis=-1)  # Add channel dimension for grayscale
        img = np.expand_dims(img, axis=0)  # Add batch dimension

        # Predict the class
        predictions = model.predict(img, verbose=0)  # verbose = 0 to suppress the output
        class_index = np.argmax(predictions[0])
        class_label = class_labels[class_index]

        # Display the label on the frame
        cv2.putText(frame, f'Class: {class_label}', (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)

        # Convert the frame to a format suitable for PyQt
        frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        height, width, channel = frame.shape
        bytes_per_line = 3 * width
        q_img = QtGui.QImage(frame.data, width, height, bytes_per_line, QtGui.QImage.Format_RGB888)
        window.camera_feed.setPixmap(QtGui.QPixmap.fromImage(q_img))

    # Release the camera
    cap.release()
    print("Camera feed thread terminated.")

class MainWindow(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Chinese Calligraphy Robot")
        self.setGeometry(100, 100, 2400, 1500)

        # Create central widget
        self.central_widget = QtWidgets.QWidget(self)
        self.setCentralWidget(self.central_widget)

        # Main layout
        self.layout = QtWidgets.QGridLayout(self.central_widget)

        # Camera feed
        self.camera_feed = QtWidgets.QLabel()
        self.camera_feed.setFixedSize(640, 480)
        self.camera_feed.setStyleSheet("background-color: black; color: white;")
        self.layout.addWidget(self.camera_feed, 0, 0)

        # 3D Plot
        self.plot_frame = QtWidgets.QFrame(self)
        self.layout.addWidget(self.plot_frame, 0, 1)

        self.fig = plt.figure(figsize=(10, 8))
        self.canvas = FigureCanvas(self.fig)
        self.layout.addWidget(self.canvas, 0, 1)

        self.ax = self.fig.add_subplot(111, projection='3d')
        self.line, = self.ax.plot([], [], [], 'b-', label='Hermite Curve')
        self.point, = self.ax.plot([], [], [], 'ro')  # Current point
        self.ax.set_xlim(300, -300)
        self.ax.set_ylim(-300, 300)
        self.ax.set_zlim(-100, 500)
        self.ax.set_xlabel('X')
        self.ax.set_ylabel('Y')
        self.ax.set_zlabel('Z')
        self.ax.set_title('3D Hermite Curve')

        # Control Buttons
        self.create_control_buttons()

        # Update labels
        self.update_labels()

        self.show()

    def create_control_buttons(self):
        # Emergency Button
        emergency_button = QtWidgets.QPushButton("Emergency")
        emergency_button.clicked.connect(self.emergency)
        self.layout.addWidget(emergency_button, 1, 0)

        # Reset Emergency Button
        reset_emergency_button = QtWidgets.QPushButton("Reset Emergency")
        reset_emergency_button.clicked.connect(self.reset_emergency)
        self.layout.addWidget(reset_emergency_button, 2, 0)

        # Mode Frame
        mode_frame = QtWidgets.QFrame(self)
        self.layout.addWidget(mode_frame, 3, 0)
        mode_layout = QtWidgets.QVBoxLayout(mode_frame)

        self.mode_label = QtWidgets.QLabel("Mode: manual")
        mode_layout.addWidget(self.mode_label)

        modes = ["Manual Mode", "Hermite Mode", "Character Mode", "Word Mode", "Calibration Mode"]
        for mode in modes:
            button = QtWidgets.QPushButton(mode)
            button.clicked.connect(lambda _, m=mode: self.update_mode(m))
            mode_layout.addWidget(button)

        # XYZ Control Frame
        control_frame = QtWidgets.QFrame(self)
        self.layout.addWidget(control_frame, 4, 0)
        control_layout = QtWidgets.QGridLayout(control_frame)

        self.x_label = QtWidgets.QLabel(f"X: {x:.2f}")
        control_layout.addWidget(self.x_label, 0, 1)
        self.create_axis_control(control_layout, "X", 0)

        self.y_label = QtWidgets.QLabel(f"Y: {y:.2f}")
        control_layout.addWidget(self.y_label, 1, 1)
        self.create_axis_control(control_layout, "Y", 1)

        self.z_label = QtWidgets.QLabel(f"Z: {z:.2f}")
        control_layout.addWidget(self.z_label, 2, 1)
        self.create_axis_control(control_layout, "Z", 2)

        self.angle_label = QtWidgets.QLabel(f"Angle: {angle:.2f}")
        control_layout.addWidget(self.angle_label, 3, 1)
        self.create_angle_control(control_layout)

        self.claw_label = QtWidgets.QLabel(f"Claw: {claw:.2f}")
        control_layout.addWidget(self.claw_label, 4, 1)
        self.create_claw_control(control_layout)

        # Characters Frame
        self.create_characters_frame()

    def create_axis_control(self, layout, axis, row):
        # Add buttons for increasing and decreasing the axis value
        increase_button = QtWidgets.QPushButton(f"{axis}+")
        decrease_button = QtWidgets.QPushButton(f"{axis}-")
        layout.addWidget(increase_button, row, 0)
        layout.addWidget(decrease_button, row, 2)

        # Connect the buttons to the respective functions
        if axis == "X":
            increase_button.clicked.connect(lambda: self.update_variable("x", 1))
            decrease_button.clicked.connect(lambda: self.update_variable("x", -1))
        elif axis == "Y":
            increase_button.clicked.connect(lambda: self.update_variable("y", 1))
            decrease_button.clicked.connect(lambda: self.update_variable("y", -1))
        elif axis == "Z":
            increase_button.clicked.connect(lambda: self.update_variable("z", 1))
            decrease_button.clicked.connect(lambda: self.update_variable("z", -1))

    def create_angle_control(self, layout):
        # Add buttons for increasing and decreasing the angle
        increase_button = QtWidgets.QPushButton("Angle+")
        decrease_button = QtWidgets.QPushButton("Angle-")
        layout.addWidget(increase_button, 3, 0)
        layout.addWidget(decrease_button, 3, 2)

        # Connect the buttons to the respective functions
        increase_button.clicked.connect(lambda: self.update_variable("angle", 0.3))
        decrease_button.clicked.connect(lambda: self.update_variable("angle", -0.3))

    def create_claw_control(self, layout):
        # Add buttons for opening and closing the claw
        open_button = QtWidgets.QPushButton("Claw Open")
        close_button = QtWidgets.QPushButton("Claw Close")
        layout.addWidget(open_button, 4, 0)
        layout.addWidget(close_button, 4, 2)

        # Connect the buttons to the respective functions
        open_button.clicked.connect(lambda: self.update_variable("claw", -0.5))
        close_button.clicked.connect(lambda: self.update_variable("claw", 0.5))

    def update_variable(self, var_name, delta):
        """Update the global variable by the given delta."""
        global x, y, z, angle, claw
        if var_name == "x":
            x += delta
        elif var_name == "y":
            y += delta
        elif var_name == "z":
            z += delta
        elif var_name == "angle":
            angle += delta
        elif var_name == "claw":
            claw += delta
        self.update_labels()  # Refresh the labels to reflect the updated values

    def create_characters_frame(self):
        characters_frame = QtWidgets.QFrame(self)
        self.layout.addWidget(characters_frame, 5, 0)
        characters_layout = QtWidgets.QVBoxLayout(characters_frame)

        self.characters_label = QtWidgets.QLabel(f"Characters: {characters}")
        characters_layout.addWidget(self.characters_label)

        predefined_buttons = ["出入平安", "恭喜發財", "大吉大利", "萬事如意", "心想事成"]
        for text in predefined_buttons:
            button = QtWidgets.QPushButton(text)
            button.clicked.connect(lambda _, t=text: self.update_characters(t))
            characters_layout.addWidget(button)

        custom_characters_label = QtWidgets.QLabel("Custom Characters:")
        characters_layout.addWidget(custom_characters_label)
        self.custom_characters_entry = QtWidgets.QLineEdit()
        characters_layout.addWidget(self.custom_characters_entry)

        custom_button = QtWidgets.QPushButton("Enter")
        custom_button.clicked.connect(lambda: self.update_characters(self.custom_characters_entry.text()))
        characters_layout.addWidget(custom_button)

    def emergency(self):
        global is_emergency
        is_emergency = True

    def reset_emergency(self):
        global is_emergency
        is_emergency = False

    def update_mode(self, new_mode):
        global mode
        mode = new_mode
        self.mode_label.setText(f"Mode: {mode}")

    def update_characters(self, new_characters):
        global characters
        characters = new_characters
        self.characters_label.setText(f"Characters: {characters}")

    def update_labels(self):
        global x, y, z, angle, claw
        self.x_label.setText(f"X: {x:.2f}")
        self.y_label.setText(f"Y: {y:.2f}")
        self.z_label.setText(f"Z: {z:.2f}")
        self.angle_label.setText(f"Angle: {angle:.2f}")
        self.claw_label.setText(f"Claw: {claw:.2f}")
        self.central_widget.update()
        QtCore.QTimer.singleShot(100, self.update_labels)  # Update every 100 ms

    def plot_3d(ax, line, point):
        trajectory = []

        def update(frame):
            trajectory.append((x, y, z))
            xs, ys, zs = zip(*trajectory)
            line.set_data(xs, ys)
            line.set_3d_properties(zs)
            point.set_data([x], [y])
            point.set_3d_properties([z])
            return line, point

        ani = FuncAnimation(ax.figure, update, frames=np.arange(0, 1, 0.01), interval=10, blit=True)
        return ani


def signal_handler(sig, frame):
    global end_program
    print("Terminating program...")
    end_program = True


import signal
signal.signal(signal.SIGINT, signal_handler)

# Main program
if __name__ == "__main__":
    # Create the UI window
    app = QtWidgets.QApplication([])
    window = MainWindow()

    # Create threads for background tasks
    threads = [
        threading.Thread(target=main_control_thread),
        threading.Thread(target=output_json),
        threading.Thread(target=keyboard_input),
        threading.Thread(target=update_camera_feed, args=(window,))
    ]

    for thread in threads:
        thread.start()

    # Start the UI in the main thread
    app.exec_()

    # Wait for threads to finish
    for thread in threads:
        thread.join()

    print("Program terminated.")