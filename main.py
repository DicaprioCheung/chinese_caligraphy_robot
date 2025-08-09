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
import tkinter as tk
from tkinter import ttk
from tkinter import messagebox
import tkinter.font as tkFont
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.colors as mcolors
import traceback
from scipy.ndimage import distance_transform_edt, binary_dilation
import svgpathtools

import cv2
import tensorflow as tf
from PIL import Image, ImageTk

import os
from datetime import datetime

# Ensure the 'image' directory exists for saving pictures took with camera
if not os.path.exists('image'):
    os.makedirs('image')

if not os.path.exists('recordings'):
    os.makedirs('recordings')

take_picture = False  # Global flag to signal taking a picture
is_recording = False  # Flag to indicate if recording is active
video_writer = None  # OpenCV VideoWriter object

clear_trajectory_flag = False  # Global flag to clear the trajectory list
reboot_output_json_flag = False  # Global flag to signal rebooting the output JSON thread
reboot_camera_feed_flag = False  # Global flag to signal rebooting the camera feed thread

# Load the trained model
model = tf.keras.models.load_model('best_model.h5')

# Class labels
image_classes = ['maobi_off_paper', 'maobi_on_paper', 'no_maobi']
image_class = 'no_maobi      '

end_program = False # Global Flag to end the program
is_emergency = False # Global Flag for emergency stop of robotic arm

mode = "Manual Control"
mode_init_do_once = False
characters = '大吉大利' # '出入平安' '恭喜發財' '大吉大利' '萬事如意' '心想事成' '步步高升' '財源廣進' '福如東海' '壽比南山' '年年有餘' '笑口常開' '吉祥如意' '龍馬精神' '青春常駐' '福壽雙全' '福星高照' '福祿雙全' '福祿壽喜' '福祿壽星' '福祿壽禧'
write_char_index = 0

# Some global variables for controlling the robotic arm's position and state
x = 277.5104065
y = -13.75
z = 276.5822754
angle = 90
claw = 250

paper_height = 73
PEN_LIFT_VELOCITY = 200
PEN_LIFT_HORIZONTAL_VELOCITY = 100
PEN_LIFT_VELOCITY_3D = 300
PEN_SPEED = 1.0
STRAIGHT_PEN_SPEED = 1.0

graphics_data = None
with open('graphics.txt', 'r', encoding='utf-8') as file:
    graphics_data = [json.loads(line) for line in file]

# all inputs are 3d 
def hermite_curve(p0, v0, p1, v1, t):
    t = np.array(t).reshape(-1, 1)  # Ensure t is a numpy array and reshape to (n, 1)
    h00 = 2 * t**3 - 3 * t**2 + 1
    h10 = t**3 - 2 * t**2 + t
    h01 = -2 * t**3 + 3 * t**2
    h11 = t**3 - t**2

    p0, p1, v0, v1 = map(np.array, (p0, p1, v0, v1))  # Ensure points and tangents are numpy arrays
    p0 = p0.reshape(1, -1)
    p1 = p1.reshape(1, -1)
    v0 = v0.reshape(1, -1)
    v1 = v1.reshape(1, -1)

    curve = h00 * p0 + h10 * v0 + h01 * p1 + h11 * v1
    return curve
    
# Function to create a binary array from SVG stroke
def create_binary_array(stroke, num=100):
    binary_array = np.ones((1024, 1024), dtype=np.uint8)
    
    path = svgpathtools.parse_path(stroke)
    for segment in path:
        for t in np.linspace(0, 1, num=num):
            point = segment.point(t)
            x = (1024 - np.clip(point.real, 0, 1024)).astype(int)
            y = (np.clip(point.imag, -124, 900) + 124).astype(int)
            binary_array[y, x] = 0

    return binary_array

# Function to find the largest fitting circle
def largest_fitting_circle(binary_array, points, correction=False):
    distance_transform = distance_transform_edt(binary_array == 1)
    largest_circles = []
    
    for point in points:
        y, x = point[1], point[0]
        if 0 <= y < distance_transform.shape[0] and 0 <= x < distance_transform.shape[1]:
            radius = distance_transform[y, x]
            largest_circles.append([point[0], point[1], radius])
    
    if correction:
        for i in range(len(largest_circles)-1, 0, -1):
            direction = np.array(largest_circles[i][0:2]) - np.array(largest_circles[i-1][0:2])
            direction = direction / np.linalg.norm(direction)
            if largest_circles[i][2] > 20:
                largest_circles[i][0] += direction[0] * (largest_circles[i][2] - 20 + 50)
                largest_circles[i][1] += direction[1] * (largest_circles[i][2] - 20 + 50)
            else:
                largest_circles[i][0] += direction[0] * 10
                largest_circles[i][1] += direction[1] * 10
    return largest_circles

def output_json():
    global x, y, z, angle, claw, is_emergency, end_program, reboot_output_json_flag

    ports = serial.tools.list_ports.comports()
    for port in ports:
        print(port.device)

    no_serial_connection = False
    if len(ports) == 0:
        ser = None  # No serial port found, set to None
        print('Error, no Serial port found')
        no_serial_connection = True
    else:
        try:
            ser = serial.Serial("COM4", 115200)  # Change "COM4" to your actual port
            print('Connected to Serial port')
        except:
            ser = None  # If connection fails, set to None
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
                "T":2,
                "P1":x,
                "P2":y,
                "P3":z,
                "P4":angle,
                "P5":claw,
                "S1":10,
                "S5":200
            })
        
        # print(data)

        if reboot_output_json_flag:
            print("rebooting output JSON thread...")
            if ser is not None:
                ser.close()
            time.sleep(3)
            reboot_output_json_flag = False
            try:
                ser = serial.Serial("COM4", 115200)  # Change "COM4" to your actual port
                print('Connected to Serial port')
                no_serial_connection = False
            except:
                print('Error, cannot connect to Serial port')
                no_serial_connection = True
            continue

        if not no_serial_connection:
            ser.write(data.encode())
        time.sleep(0.02)
    
    print("Output JSON thread terminated.")

def update_mode(new_mode):
    global mode, mode_init_do_once
    mode = new_mode
    mode_init_do_once = True

def update_characters(new_characters):
    if mode == "2D Spline write Character" or mode == "2D Spline write Fai Chun": 
        return
    if new_characters is None:
        return
    
    # Filter out punctuation marks
    punctuation = "，。！？,.!?*"  # Add any other characters you want to filter
    new_characters = ''.join(c for c in new_characters if c not in punctuation)
    
    # Replace characters not in graphics_data with 乂
    valid_characters = {entry['character'] for entry in graphics_data}  # Create a set of valid characters
    new_characters = ''.join(c if c in valid_characters else '乂' for c in new_characters)
    
    global characters
    characters = new_characters

def keyboard_input():
    global x, y, z, paper_height, angle, claw, is_emergency, end_program, take_picture, is_recording, video_writer
    
    turn_off_keyboard_input = True
    try:
        while True:
            if end_program:
                break

            if keyboard.is_pressed('f3') and not is_recording:
                # Start recording
                is_recording = True
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                video_filename = f"recordings/recording_{timestamp}.avi"
                fourcc = cv2.VideoWriter_fourcc(*'XVID')  # Codec for AVI files
                video_writer = cv2.VideoWriter(video_filename, fourcc, 20.0, (640, 480))  # 20 FPS, 640x480 resolution
                print(f"Started recording: {video_filename}")

            if keyboard.is_pressed('f4') and is_recording:
                # Stop recording
                is_recording = False
                if video_writer is not None:
                    video_writer.release()
                    video_writer = None
                print("Stopped recording.")

            if keyboard.is_pressed('f5') and not turn_off_keyboard_input:
                turn_off_keyboard_input = True
                print(f"Keyboard input handling disabled.")
            if keyboard.is_pressed('f6') and turn_off_keyboard_input:
                turn_off_keyboard_input = False
                print(f"Keyboard input handling enabled.")

            if keyboard.is_pressed('esc'):
                end_program = True
                break

            if turn_off_keyboard_input:
                # If we are in emergency mode, skip keyboard input handling
                time.sleep(0.02)
                continue

            if keyboard.is_pressed(' '):
                is_emergency = True
                update_mode("Manual Control")
            if keyboard.is_pressed('\b'):
                is_emergency = False

            # Handle "Delete" key to clear the trajectory
            if keyboard.is_pressed('delete'):
                global clear_trajectory_flag
                clear_trajectory_flag = True  # Signal to clear the trajectory list

            if keyboard.is_pressed('f1'):
                global reboot_output_json_flag
                reboot_output_json_flag = True
            if keyboard.is_pressed('f2'):
                global reboot_camera_feed_flag
                reboot_camera_feed_flag = True

            if keyboard.is_pressed('1'):
                update_mode("Manual Control")
            if keyboard.is_pressed('2'):
                update_mode("Hermite Curve back to start")
            if keyboard.is_pressed('3'):
                update_mode("2D Spline write Character")
            if keyboard.is_pressed('4'):
                update_mode("2D Spline write Fai Chun")
            if keyboard.is_pressed('5'):
                update_mode("Writing Height Calibration")
            if keyboard.is_pressed('6'):
                update_mode("3D Spline write Character")
            if keyboard.is_pressed('7'):
                update_mode("3D Spline write Fai Chun")
            if keyboard.is_pressed('8'):
                update_mode("Straight Line back to start")
            if keyboard.is_pressed('9'):
                update_mode("Straight Line write Character")
            if keyboard.is_pressed('0'):
                update_mode("Straight Line write Fai Chun")


            if keyboard.is_pressed('p'):
                take_picture = True  # Signal to take a picture
            
            if keyboard.is_pressed('w'):
                update_mode("Manual Control")
                x += 1
            if keyboard.is_pressed('s'):
                update_mode("Manual Control")
                x -= 1
            if keyboard.is_pressed('a'):
                update_mode("Manual Control")
                y += 1
            if keyboard.is_pressed('d'):
                update_mode("Manual Control")
                y -= 1
            if keyboard.is_pressed('r'):
                update_mode("Manual Control")
                z += 1
            if keyboard.is_pressed('f'):
                update_mode("Manual Control")
                z -= 1
            if keyboard.is_pressed('t'):
                update_mode("Manual Control")
                angle += 0.3
            if keyboard.is_pressed('g'):
                update_mode("Manual Control")
                angle -= 0.3
            if keyboard.is_pressed('y'):
                update_mode("Manual Control")
                claw += 0.5
            if keyboard.is_pressed('h'):
                update_mode("Manual Control")
                claw -= 0.5

            time.sleep(0.02)

        print("Keyboard input thread terminated.")
    except Exception as e:
        print(e)
        traceback.print_exc()
        is_emergency = True
        end_program = True

def main_control_thread():
    global x, y, z, paper_height, angle, claw, is_emergency, end_program, mode, mode_init_do_once, characters, write_char_index, image_class

    try:
        p0 = [x, y, z]
        v0 = [100, 0, 0]
        p1 = [250, 0, 250]
        v1 = [0, 100, 0]
        t = 0

        strokes = None
        stroke_index = 0
        median_index = 0
        character_index = 0
        straight_line_state = 'moving' # 'lift up' 'moving' 'put down' 'writing'

        character = '大' ## 大吉大利
        char_x = 250
        char_y = 0

        path_length = 0
        delay = 0
        DELAY = 20
        STRAIGHT_DELAY = 20
        LIFT_UP_HEIGHT = 50

        start_time = 0

        def find_strokes(character, char_x, char_y, correction = False, size=100):
            global paper_height, graphics_data
            """Find the strokes for the given character in the graphics data."""
            for entry in graphics_data:
                if entry['character'] == character:
                    strokes = entry['strokes']
                    medians = entry['medians']
                    output_strokes = []
                    for i, stroke in enumerate(strokes):
                        # Create a binary array for the current stroke
                        binary_array = create_binary_array(stroke)
                        
                        # Get median points for the current stroke
                        median_points = [(1024 - point[0], point[1] + 124) for point in medians[i]]
                        
                        # Find largest fitting circles for the median points
                        processed_stroke = largest_fitting_circle(binary_array, median_points, correction)

                        # Append the processed stroke data
                        processed_stroke = [[
                            float(point[0]) / 1024 * size + char_x, 
                            float(point[1]) / 1024 * size + char_y, 
                            paper_height + (20 - float(point[2])) / 4 # point[2]: average 20, min 0 max 60
                        ] for point in processed_stroke]
                        
                        output_strokes.append(processed_stroke)
                    return output_strokes
            return None
        
        def calculate_curve_length(p0, v0, p1, v1, num_samples=100):
            length = 0
            for i in range(num_samples - 1):
                t0 = i / (num_samples - 1)
                t1 = (i + 1) / (num_samples - 1)
                p0_t0 = hermite_curve(p0, v0, p1, v1, t0)
                p0_t1 = hermite_curve(p0, v0, p1, v1, t1)
                length += np.linalg.norm(p0_t1 - p0_t0)
            return length

        def hermite_curve_init(_p0=None, _v0=[0, 0, 100], _p1=[250, 0, 250], _v1=[0, 0, 0]):
            global x, y, z
            nonlocal t, p0, v0, p1, v1, path_length
            t = 0
            if _p0 is None:
                p0 = [x, y, z]  # Use global x, y, z for _p0 by default
            else:
                p0 = _p0
            v0 = _v0
            p1 = _p1
            v1 = _v1
            path_length = calculate_curve_length(p0, v0, p1, v1)
        
        # return True if the curve is finished
        def hermite_curve_run():
            global x, y, z
            nonlocal t, p0, v0, p1, v1, path_length
            temp = hermite_curve(p0, v0, p1, v1, t)
            x = temp[0][0]
            y = temp[0][1]
            z = temp[0][2]
            
            if t < 1:
                if path_length == 0:
                    path_length = calculate_curve_length(p0, v0, p1, v1)
                t = t +  PEN_SPEED / path_length
                if t >= 1:
                    t = 1
                return False
            else:
                t = 1
                path_length = 0
                return True

        def character_init(_character, _char_x, _char_y):
            nonlocal strokes, stroke_index, median_index, delay
            strokes = find_strokes(_character, _char_x, _char_y)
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
            delay = DELAY
            return True
        
        # return True if the character is finished
        def character_run():
            nonlocal strokes, stroke_index, median_index, delay
            if hermite_curve_run():
                if delay > 0:
                    delay -= 1
                    return False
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
                            [strokes[stroke_index-1][len(strokes[stroke_index-1]) - 1][0], strokes[stroke_index-1][len(strokes[stroke_index-1]) - 1][1], paper_height],
                            [0, 0, PEN_LIFT_VELOCITY],
                            [strokes[stroke_index][median_index][0], strokes[stroke_index][median_index][1], paper_height],
                            [0, 0, -PEN_LIFT_VELOCITY]
                        )
                        delay = DELAY
                else:
                    # go to next point in the stroke
                    prev_p0 = np.array(strokes[stroke_index][max(median_index - 2, 0)])
                    this_p0 = np.array(strokes[stroke_index][median_index - 1])
                    this_p1 = np.array(strokes[stroke_index][median_index]) 
                    next_p1 = np.array(strokes[stroke_index][min(median_index + 1, len(strokes[stroke_index]) - 1)]) 

                    prev_p0[2] = paper_height
                    this_p0[2] = paper_height
                    this_p1[2] = paper_height
                    next_p1[2] = paper_height

                    v0_magnitude = min(np.linalg.norm(this_p1 - this_p0), np.linalg.norm(this_p0 - prev_p0)) / np.linalg.norm(this_p1 - prev_p0)
                    this_v0 = (this_p1 - prev_p0) * v0_magnitude

                    v1_magnitude = min(np.linalg.norm(next_p1 - this_p1), np.linalg.norm(this_p1 - this_p0)) / np.linalg.norm(next_p1 - this_p0)
                    this_v1 = (next_p1 - this_p1) * v1_magnitude

                    this_v0[2] = 0
                    this_v1[2] = 0
                    
                    hermite_curve_init(
                        this_p0.tolist(),  # Start point of the current segment
                        this_v0.tolist(),  # Tangent at the start point
                        this_p1.tolist(),  # End point of the current segment
                        this_v1.tolist()   # Tangent at the end point
                    )
            return False
        
        def character_3d_init(_character, _char_x, _char_y, _temp_p0=None, _temp_v0=None):
            nonlocal strokes, stroke_index, median_index, delay
            global is_on_paper
            strokes = find_strokes(_character, _char_x, _char_y, correction=True, size=100)
            if strokes is None:
                print(f"Character '{_character}' not found in graphics data.")
                return False

            stroke_index = 0
            median_index = 0

            hermite_curve_init(
                [x, y, z] if _temp_p0 is None else _temp_p0,  # Use provided temp p0 if available
                [0, 0, PEN_LIFT_VELOCITY_3D] if _temp_v0 is None else _temp_v0,  # Use provided temp v0 if available
                strokes[stroke_index][median_index],
                [0, 0, -PEN_LIFT_VELOCITY_3D]
            )
            is_on_paper = False
            delay = DELAY
            return True
        
        # return is_finished, final_position, final_velocity
        def character_3d_run():
            nonlocal strokes, stroke_index, median_index, delay
            if hermite_curve_run():
                if delay > 0:
                    delay -= 1
                    return False, None, None
                
                median_index += 1
                if median_index >= len(strokes[stroke_index]):
                    median_index = 0
                    stroke_index += 1
                    if stroke_index >= len(strokes):
                        # last lift up
                        last_v1 = np.array(strokes[len(strokes)-1][len(strokes[len(strokes)-1]) - 1]) - np.array(strokes[len(strokes)-1][len(strokes[len(strokes)-1]) - 2])
                        normalized_last_v1 = last_v1 / np.linalg.norm(last_v1)
                        this_v0 = normalized_last_v1 * PEN_LIFT_HORIZONTAL_VELOCITY
                        # this_v0[2] = PEN_LIFT_VELOCITY
                        
                        return True, strokes[len(strokes)-1][len(strokes[len(strokes)-1]) - 1], this_v0
                    else:
                        # lift up and go to next stroke
                        last_v1 = np.array(strokes[stroke_index-1][len(strokes[stroke_index-1]) - 1]) - np.array(strokes[stroke_index-1][len(strokes[stroke_index-1]) - 2])
                        last_v1 = last_v1 / np.linalg.norm(last_v1) * PEN_LIFT_HORIZONTAL_VELOCITY
                        hermite_curve_init(
                            strokes[stroke_index-1][len(strokes[stroke_index-1]) - 1],
                            last_v1.tolist(),
                            strokes[stroke_index][median_index],
                            [0, 0, -PEN_LIFT_VELOCITY_3D]
                        )
                        delay = DELAY
                else:
                    # go to next point in the stroke
                    prev_p0 = np.array(strokes[stroke_index][max(median_index - 2, 0)])
                    this_p0 = np.array(strokes[stroke_index][median_index - 1])
                    this_p1 = np.array(strokes[stroke_index][median_index]) 
                    next_p1 = np.array(strokes[stroke_index][min(median_index + 1, len(strokes[stroke_index]) - 1)]) 

                    v0_magnitude = min(np.linalg.norm(this_p1 - this_p0), np.linalg.norm(this_p0 - prev_p0)) / np.linalg.norm(this_p1 - prev_p0)
                    this_v0 = (this_p1 - prev_p0) * v0_magnitude

                    v1_magnitude = min(np.linalg.norm(next_p1 - this_p1), np.linalg.norm(this_p1 - this_p0)) / np.linalg.norm(next_p1 - this_p0)
                    this_v1 = (next_p1 - this_p1) * v1_magnitude

                    hermite_curve_init(
                        this_p0.tolist(),  # Start point of the current segment
                        this_v0.tolist(),  # Tangent at the start point
                        this_p1.tolist(),  # End point of the current segment
                        this_v1.tolist()   # Tangent at the end point
                    )
            return False, None, None
        
        
        def move_straight(p0, p1, t):
            return np.array(p0) + (np.array(p1) - np.array(p0)) * t
        
        def calculate_straight_length(p0, p1):
            return np.linalg.norm(np.array(p1) - np.array(p0))
        
        def straight_line_init(_p0=None, _p1=[250, 0, 250]):
            global x, y, z
            nonlocal t, p0, p1, path_length
            t = 0
            if _p0 is None:
                p0 = [x, y, z]
            else:
                p0 = _p0
            p1 = _p1
            path_length = calculate_straight_length(p0, p1)
        
        def straight_line_run():
            global x, y, z
            nonlocal t, p0, p1, path_length
            temp = move_straight(p0, p1, t)
            x = temp[0]
            y = temp[1]
            z = temp[2]
            
            if t < 1:
                if path_length == 0:
                    path_length = calculate_straight_length(p0, p1)
                t = t +  STRAIGHT_PEN_SPEED / path_length
                if t >= 1:
                    t = 1
                return False
            else:
                t = 1
                path_length = 0
                return True
            
        def character_straight_init(_character, _char_x, _char_y):
            nonlocal strokes, stroke_index, median_index, delay, straight_line_state
            strokes = find_strokes(_character, _char_x, _char_y)
            if strokes is None:
                print(f"Character '{_character}' not found in graphics data.")
                return False

            stroke_index = 0
            median_index = 0
            if z < paper_height + LIFT_UP_HEIGHT:
                straight_line_init(
                    [x, y, z],
                    [x, y, paper_height + LIFT_UP_HEIGHT]
                )
                straight_line_state = 'lift up'
            else:
                straight_line_init(
                    [x, y, z],
                    [strokes[stroke_index][median_index][0], strokes[stroke_index][median_index][1], paper_height + LIFT_UP_HEIGHT]
                )
                straight_line_state = 'moving'

            delay = STRAIGHT_DELAY
            return True
        
        # return True if the character is finished
        def character_straight_run():
            nonlocal strokes, stroke_index, median_index, delay, straight_line_state
            if straight_line_run():
                if delay > 0:
                    delay -= 1
                    return False
                if straight_line_state == 'lift up':
                    straight_line_state = 'moving'
                    straight_line_init(
                        [x, y, z],
                        [strokes[stroke_index][median_index][0], strokes[stroke_index][median_index][1], paper_height + LIFT_UP_HEIGHT]
                    )
                    delay = STRAIGHT_DELAY
                    return False
                elif straight_line_state == 'moving':
                    straight_line_state = 'put down'
                    straight_line_init(
                        [x, y, z],
                        [strokes[stroke_index][median_index][0], strokes[stroke_index][median_index][1], paper_height]
                    )
                    delay = STRAIGHT_DELAY
                    return False
                elif straight_line_state == 'put down':
                    straight_line_state = 'writing'

                median_index += 1
                if median_index >= len(strokes[stroke_index]):
                    median_index = 0
                    stroke_index += 1
                    if stroke_index >= len(strokes):
                        # if finish writing this character:
                        return True
                    else:
                        # lift up and go to next stroke
                        straight_line_init(
                            [x, y, z],
                            [x, y, paper_height + LIFT_UP_HEIGHT]
                        )
                        straight_line_state = 'lift up'
                        delay = STRAIGHT_DELAY
                else:
                    # go to next point in the stroke
                    straight_line_init(
                        [strokes[stroke_index][median_index - 1][0], strokes[stroke_index][median_index - 1][1], paper_height],
                        [strokes[stroke_index][median_index][0], strokes[stroke_index][median_index][1], paper_height]
                    )
                    straight_line_state = 'writing'
                    # if median_index == len(strokes[stroke_index]) - 1:
                    delay = STRAIGHT_DELAY
            return False

        while True:
            if end_program:
                break
            
            if mode == "Manual Control":
                mode_init_do_once = False
            elif mode == "Hermite Curve back to start":
                if mode_init_do_once:
                    mode_init_do_once = False
                    hermite_curve_init()

                if hermite_curve_run(): # if the curve is finished
                    update_mode("Manual Control")
            elif mode == "Straight Line back to start":
                if mode_init_do_once:
                    mode_init_do_once = False
                    straight_line_init()

                if straight_line_run(): # if the straight line is finished
                    update_mode("Manual Control")
            elif mode == "2D Spline write Character":
                if mode_init_do_once:
                    mode_init_do_once = False
                    character = characters[write_char_index]
                    char_x = 250
                    char_y = 50 - 90 * write_char_index
                    if not character_init(character, char_x, char_y):
                        update_mode("Manual Control")
                        time.sleep(0.02)
                        continue
                    start_time = time.time()  # Start the timer for delay

                if character_run(): # if the character is finished
                    # final lift up the pen from paper
                    mode = "Hermite Curve back to start"
                    hermite_curve_init(
                        [x, y, z],
                        [0, 0, 250],
                        [277.5104065, -13.75, 276.5822754],
                        [0, 0, 0]
                    )
                    time.sleep(0.02)
                    print(f"Finished writing character '{character}' in {time.time() - start_time:.2f} seconds using 2D Spline.")
                    continue
            elif mode == "3D Spline write Character":
                if mode_init_do_once:
                    mode_init_do_once = False
                    character = characters[write_char_index]
                    char_x = 250
                    char_y = 50 - 90 * write_char_index
                    if not character_3d_init(character, char_x, char_y):
                        update_mode("Manual Control")
                        time.sleep(0.02)
                        continue
                    start_time = time.time()  # Start the timer for delay
                
                finished_char, temp_p0, temp_v0 = character_3d_run()
                if finished_char: # if the character is finished
                    # final lift up the pen from paper
                    mode = "Hermite Curve back to start"
                    hermite_curve_init(
                        [x, y, z],
                        [0, 0, 250],
                        [277.5104065, -13.75, 276.5822754],
                        [0, 0, 0]
                    )
                    time.sleep(0.02)
                    print(f"Finished writing character '{character}' in {time.time() - start_time:.2f} seconds using 3D Spline.")
                    continue
            elif mode == "Straight Line write Character":
                if mode_init_do_once:
                    mode_init_do_once = False
                    character = characters[write_char_index]
                    char_x = 250
                    char_y = 50 - 90 * write_char_index
                    if not character_straight_init(character, char_x, char_y):
                        update_mode("Manual Control")
                        time.sleep(0.02)
                        continue
                    start_time = time.time()  # Start the timer for delay

                if character_straight_run(): # if the character is finished
                    mode = "Straight Line back to start"
                    straight_line_init(
                        [x, y, z],
                        [x, y, paper_height + LIFT_UP_HEIGHT]
                    )
                    time.sleep(0.02)
                    print(f"Finished writing character '{character}' in {time.time() - start_time:.2f} seconds using Straight Line.")
                    continue
            elif mode == "2D Spline write Fai Chun":
                if mode_init_do_once:
                    mode_init_do_once = False
                    character_index = 0
                    character = characters[character_index]

                    char_x = 250
                    char_y = 50 

                    if not character_init(character, char_x, char_y):
                        update_mode("Manual Control")
                        time.sleep(0.02)
                        continue
                    start_time = time.time()  # Start the timer for delay

                if character_run(): # if the character is finished
                    character_index += 1 # go to next character
                    if character_index >= len(characters): # if finish writing all characters
                        # final lift up the pen from paper
                        mode = "Hermite Curve back to start"
                        hermite_curve_init(
                            [x, y, z],
                            [0, 0, 250],
                            [277.5104065, -13.75, 276.5822754],
                            [0, 0, 0]
                        )
                        time.sleep(0.02)
                        print(f"Finished writing Fai Chun {characters} in {time.time() - start_time:.2f} seconds using 2D Spline.")
                        continue
                    
                    character = characters[character_index]
                    char_x = 250
                    char_y -= 90
                    
                    if not character_init(character, char_x, char_y):
                        update_mode("Manual Control")
                        time.sleep(0.02)
                        continue
            elif mode == "3D Spline write Fai Chun":
                if mode_init_do_once:
                    mode_init_do_once = False
                    character_index = 0
                    character = characters[character_index]

                    char_x = 250
                    char_y = 50 

                    if not character_3d_init(character, char_x, char_y):
                        update_mode("Manual Control")
                        time.sleep(0.02)
                        continue
                    start_time = time.time()  # Start the timer for delay

                finished_char, temp_p0, temp_v0 = character_3d_run()
                if finished_char: # if the character is finished
                    character_index += 1 # go to next character
                    if character_index >= len(characters): # if finish writing all characters
                        # final lift up the pen from paper
                        mode = "Hermite Curve back to start"
                        hermite_curve_init(
                            [x, y, z],
                            [0, 0, 250],
                            [277.5104065, -13.75, 276.5822754],
                            [0, 0, 0]
                        )
                        time.sleep(0.02)
                        print(f"Finished writing Fai Chun {characters} in {time.time() - start_time:.2f} seconds using 3D Spline.")
                        continue
                    
                    character = characters[character_index]
                    char_x = 250
                    char_y -= 90
                    
                    if not character_3d_init(character, char_x, char_y, temp_p0, temp_v0):
                        update_mode("Manual Control")
                        continue
            elif mode == "Straight Line write Fai Chun":
                if mode_init_do_once:
                    mode_init_do_once = False
                    character_index = 0
                    character = characters[character_index]

                    char_x = 250
                    char_y = 50 

                    if not character_straight_init(character, char_x, char_y):
                        update_mode("Manual Control")
                        time.sleep(0.02)
                        continue
                    start_time = time.time()  # Start the timer for delay

                if character_straight_run(): # if the character is finished
                    character_index += 1 # go to next character
                    if character_index >= len(characters):
                        mode = "Straight Line back to start"
                        straight_line_init(
                            [x, y, z],
                            [x, y, paper_height + LIFT_UP_HEIGHT]
                        )
                        time.sleep(0.02)
                        print(f"Finished writing Fai Chun {characters} in {time.time() - start_time:.2f} seconds using Straight Line.")
                        continue
                    
                    character = characters[character_index]
                    char_x = 250
                    char_y -= 90

                    if not character_straight_init(character, char_x, char_y):
                        update_mode("Manual Control")
                        time.sleep(0.02)
                        continue

            elif mode == "Writing Height Calibration":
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
                        x += 0.05
                        z -= 0.1
                    else:
                        z -= 0.05
                        
                    if image_class == 'maobi_on_paper':
                        calibration_stage = 2
                        delay = 100

                    if z <= 20:
                        z = 20
                        update_mode("Manual Control")
                elif calibration_stage == 2:
                    if delay > 0:
                        delay -= 1
                    else:
                        calibration_stage = 3
                elif calibration_stage == 3:
                    z += 0.3
                    if image_class != 'maobi_on_paper':
                        paper_height = z
                        update_mode("Manual Control")

                    if z >= 100:
                        z = 100
                        update_mode("Manual Control")
                
            time.sleep(0.02)

        print("Main control thread terminated.")

    except Exception as e:
        print(e)
        traceback.print_exc()
        is_emergency = True
        end_program = True

camera_feed_on = True
def update_camera_feed():
    global end_program, image_class, img_tk, take_picture, reboot_camera_feed_flag, camera_feed_on, is_recording, video_writer
    
    camera_index = 0
    # Start capturing from the USB camera
    cap = cv2.VideoCapture(1)
    while True:
        if end_program:
            break

        if reboot_camera_feed_flag:
            reboot_camera_feed_flag = False
            print("rebooting USB camera thread...")
            cap.release()
            time.sleep(1)
            # Toggle the camera index between 0 and 1
            camera_index = 1 - camera_index
            cap = cv2.VideoCapture(camera_index)
            continue
        
        if not cap.isOpened():
            print("Error: Could not open USB camera.")
            cap.release()
            time.sleep(1)
            # Toggle the camera index between 0 and 1
            camera_index = 1 - camera_index
            cap = cv2.VideoCapture(camera_index)
            continue

        if not camera_feed_on:  # Check if the camera feed is toggled off
            # If the camera feed is off, wait and skip processing
            time.sleep(0.5)
            continue

        ret, frame = cap.read()
        if not ret:
            print("Error: Could not read frame.")
            cap.release()
            time.sleep(1)
            # Toggle the camera index between 0 and 1
            camera_index = 1 - camera_index
            cap = cv2.VideoCapture(camera_index)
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
        predictions = model.predict(img, verbose = 0) # verbose = 0 to suppress the output
        class_index = np.argmax(predictions[0])
        if z <= 67.3: image_class = "maobi_on_paper"
        else: image_class = image_classes[class_index]

        # Display the label on the frame
        # cv2.putText(frame, f'Class: {image_class}', (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)

        # Record the video if recording is active
        if is_recording and video_writer is not None:
            video_writer.write(frame)

        # Convert the frame to a format suitable for tkinter
        frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        try:
            img_tk = ImageTk.PhotoImage(image=Image.fromarray(frame))
        except:
            if end_program:
                break
    
    # Release the camera and close the window
    cap.release()
    if video_writer is not None:
        video_writer.release()  # Release the video writer when the thread ends
    
    print("Camera feed thread terminated.")

def create_ui():
    global camera_feed, root, img_tk, write_char_index
    root = tk.Tk()
    root.title("Chinese Calligraphy Robot")
    root.geometry("2880x1800")  # Set the initial size of the window

    # Bind the close button (X) to set end_program = True
    root.protocol("WM_DELETE_WINDOW", lambda: globals().__setitem__('end_program', True))

    # Create a 3x3 grid layout
    root.grid_columnconfigure(0, weight=1)
    root.grid_columnconfigure(1, weight=1)
    root.grid_columnconfigure(2, weight=1)
    
    # Set the default font size
    default_font = tkFont.Font(family="TkDefaultFont", size=22)
    subheader_font = tkFont.Font(family="TkDefaultFont", size=28)
    header_font = tkFont.Font(family="TkDefaultFont", size=36)

    # Camera frame
    camera_frame = tk.Frame(root)  # Frame for the camera feed
    camera_frame.grid(row=0, column=0, sticky="nsew")  # Place the frame in the grid

    step_1_label = tk.Label(camera_frame, text="Step 1: Calibrate Writing Height", font=header_font)
    step_1_label.grid(row=0, column=0, columnspan=3, sticky="w", padx=10, pady=10)

    predicted_class_label = tk.Label(camera_frame, text="Predicted Class: ", font=subheader_font)
    predicted_class_label.grid(row=1, column=0, sticky="w", padx=(10, 0), pady=10)  # Place the label in the grid
    class_label = tk.Label(camera_frame, text="no_maobi", font=subheader_font, bg="black", fg="white")
    class_label.grid(row=1, column=1, columnspan=2, sticky="ew", padx=(0, 10), pady=10)  # Place the label in the grid
    
    img_tk = ImageTk.PhotoImage(image=Image.new('RGB', (640, 480), (0, 0, 0))) # Create a black image to display initially
    camera_feed = tk.Label(camera_frame, text="Camera Feed", bg="black", fg="white", font=default_font)
    camera_feed.grid(row=2, column=0, columnspan=3, sticky="nsew", padx=10, pady=10)

    reboot_camera_button = tk.Button(
        camera_frame,
        text="Reboot Camera Feed",
        command=lambda: globals().__setitem__('reboot_camera_feed_flag', True),
        font=default_font,
        bg="red",
        fg="white"
    )
    reboot_camera_button.grid(row=3, column=0, sticky="nesw", padx=10, pady=10)

    take_picture_button = tk.Button(
        camera_frame,
        text="Take Picture",
        command=lambda: globals().__setitem__('take_picture', True),
        font=default_font,
        bg="blue",
        fg="white"
    )
    take_picture_button.grid(row=3, column=1, sticky="nesw", padx=10, pady=10)

    def toggle_camera_feed(button):
        global camera_feed_on  # Use the outer variable to toggle the state
        camera_feed_on = not camera_feed_on  # Toggle the flag

        if camera_feed_on:
            button.config(text="Turn Camera Off", bg="red", fg="white")
        else:
            button.config(text="Turn Camera On", bg="green", fg="white")
    
    camera_switch_button = tk.Button(
        camera_frame,
        text="Turn Camera Off",
        command=lambda: toggle_camera_feed(camera_switch_button),
        font=default_font,
        bg="red",
        fg="white"
    )
    camera_switch_button.grid(row=3, column=2, sticky="nesw", padx=10, pady=10)

    def update_camera_feed_gui():
        global img_tk, root, end_program, camera_feed_on
        if camera_feed_on:
            # Update the label with the live camera feed
            camera_feed.config(image=img_tk)
            camera_feed.image = img_tk
        else:
            # Display a black image when the camera is off
            black_image = ImageTk.PhotoImage(image=Image.new('RGB', (640, 480), (0, 0, 0)))
            camera_feed.config(image=black_image)
            camera_feed.image = black_image

        # Schedule the function to be called again after 20ms
        if not end_program:
            root.after(20, update_camera_feed_gui)

    # Start the camera feed update loop
    update_camera_feed_gui()

    # Calibrate frame
    auto_calibrate_label = tk.Label(camera_frame, text="Auto Calibration:", font=subheader_font)
    auto_calibrate_label.grid(row=4, column=0, columnspan=3, sticky="w", padx=10, pady=10)
    calibration_button = tk.Button(camera_frame, text="Auto Calibrate with Camera", command=lambda: update_mode("Writing Height Calibration"), font=default_font)
    calibration_button.grid(row=5, column=0, columnspan=3, sticky="nesw", padx=10, pady=10)

    manual_calibration_label = tk.Label(camera_frame, text="Manual Calibration:", font=subheader_font)
    manual_calibration_label.grid(row=6, column=0, columnspan=3, sticky="w", padx=10, pady=10)

    increase_paper_height_button = tk.Button(camera_frame, text=" + ", command=lambda: globals().__setitem__('paper_height', min(paper_height + 1, 100)), font=default_font)
    increase_paper_height_button.grid(row=7, column=0, sticky="w", padx=10, pady=10)
    paper_height_label = tk.Label(camera_frame, text=f"Writing Height: {paper_height:.2f}", font=subheader_font)
    paper_height_label.grid(row=7, column=1, pady=10)
    decrease_paper_height_button = tk.Button(camera_frame, text=" - ", command=lambda: globals().__setitem__('paper_height', max(paper_height - 1, 20)), font=default_font)
    decrease_paper_height_button.grid(row=7, column=2, sticky="e", padx=10, pady=10)

    manual_frame_label = tk.Label(camera_frame, text="Manual Control Buttons:", font=subheader_font)
    manual_frame_label.grid(row=8, column=0, columnspan=3, sticky="w", padx=10, pady=10)

    # XYZ and angle control buttons

    def start_update(var_name, delta):
        def update():
            global x, y, z, paper_height, angle, claw, end_program
            if var_name == 'x':
                x += delta
            elif var_name == 'y':
                y += delta
            elif var_name == 'z':
                z += delta
            elif var_name == 'angle':
                angle += delta
            elif var_name == 'claw':
                claw += delta
            if holding[var_name]:
                if not end_program:
                    root.after(20, update)  # Adjust the interval as needed
        holding[var_name] = True
        update()

    def stop_update(var_name):
        holding[var_name] = False

    holding = {'x': False, 'y': False, 'z': False, 'angle': False, 'claw': False}

    def create_manual_button(frame, text_plus, text_minus, var, var_name, delta, row):
        plus_button = tk.Button(frame, text=text_plus, font=default_font)
        plus_button.grid(row=row, column=0, sticky="w", padx=10, pady=10)
        plus_button.bind("<ButtonPress>", lambda event: start_update(var_name, delta))
        plus_button.bind("<ButtonRelease>", lambda event: stop_update(var_name))

        label = tk.Label(frame, text=f"{var_name}: {var:.2f}", font=default_font)
        label.grid(row=row, column=1, sticky="nesw")
        
        minus_button = tk.Button(frame, text=text_minus, font=default_font)
        minus_button.grid(row=row, column=2, sticky="e", padx=10, pady=10)
        minus_button.bind("<ButtonPress>", lambda event: start_update(var_name, -delta))
        minus_button.bind("<ButtonRelease>", lambda event: stop_update(var_name))
        return label  # Return the label so we can update it later

    # Create buttons for X, Y, Z, angle, and claw
    x_label = create_manual_button(camera_frame, "      X+       ", "       X-      ", x, 'x', 1, 9)  # X-axis control buttons
    y_label = create_manual_button(camera_frame, "      Y+       ", "       Y-      ", y, 'y', 1, 10)  # Y-axis control buttons
    z_label = create_manual_button(camera_frame, "      Z+       ", "       Z-      ", z, 'z', 1, 11)  # Z-axis control buttons
    angle_label = create_manual_button(camera_frame, "   Angle+   ", "   Angle-   ", angle, 'angle', 0.3, 12)  # Angle control buttons
    claw_label = create_manual_button(camera_frame, "Claw Close", "Claw Open", claw, 'claw', 0.5, 13)  # Claw control buttons
    
    
    # Character selection frame
    character_plot_frame = tk.Frame(root)
    character_plot_frame.grid(row=0, column=1, sticky="nsew")

    character_plot_frame.grid_columnconfigure(0, weight=10)
    character_plot_frame.grid_columnconfigure(1, weight=1)
    character_plot_frame.grid_columnconfigure(2, weight=1)

    step_2_label = tk.Label(character_plot_frame, text="Step 2: Choose Your Characters", font=header_font)
    step_2_label.grid(row=0, column=0, columnspan=2, sticky="w", padx=10, pady=10)

    # Plot 2D
    plot_2d_frame = tk.Frame(character_plot_frame)
    plot_2d_frame.grid(row=1, column=0, columnspan=2, sticky="nsew")

    # Create a matplotlib figure for 2D plotting
    fig_2d = plt.figure(figsize=(8, 8))
    ax_2d = fig_2d.add_subplot(111)
    ax_2d.set_xlim(400, 0)  # X-axis limits (left to right)
    ax_2d.set_ylim(-200, 200)  # Y-axis limits (top to bottom)
    ax_2d.set_xlabel('X')
    ax_2d.set_ylabel('Y')
    ax_2d.set_title('2D Hermite Curve')
    line_2d, = ax_2d.plot([], [], 'b-', label='Trajectory')  # Line for the trajectory
    point_2d, = ax_2d.plot([], [], 'ro')  # Point for the current position
    ax_2d.legend()
    canvas_2d = FigureCanvasTkAgg(fig_2d, master=plot_2d_frame)
    canvas_2d.get_tk_widget().pack(fill="both", expand=True)

    # Function to update the 2D plot
    def update_2d_plot(character = characters[write_char_index]):
        """
        Update the 2D plot with the strokes and largest fitting circles for the first character.
        """
        global characters, graphics_data

        # Clear the plot
        ax_2d.clear()

        # Load the character data
        data = next((entry for entry in graphics_data if entry['character'] == character), None)
        if not data:
            print(f"Character '{character}' not found in graphics data.")
            return

        strokes = data['strokes']
        medians = data['medians']

        # Initialize a cumulative binary array
        cumulative_binary_array = np.ones((1024, 1024), dtype=np.uint8)
        
        hues = np.linspace(0, 0.83, len(strokes))  # HSV hue values from red (0) to purple (0.83)
        colors = [mcolors.hsv_to_rgb([hue, 1, 1]) for hue in hues]  # Convert HSV to RGB

        for median, stroke, color in zip(medians, strokes, colors):
            binary_array = create_binary_array(stroke, 512)
            cumulative_binary_array = np.logical_and(cumulative_binary_array, binary_array)

            # Get the median points for the current stroke
            median = [(1024 - point[0], point[1] + 124) for point in median]

            # Find the largest fitting circles for the median points
            largest_circles = largest_fitting_circle(binary_array, median)
            # largest_circles = largest_fitting_circle(binary_array, median, correction=True)

            # Draw circles for the largest fitting circles
            for (x, y, radius) in largest_circles:
                if radius > 0:
                    circle = plt.Circle((x, y), 8, color=color, fill=True)
                    # circle = plt.Circle((x, y), 8, color='red', fill=True)
                    # circle = plt.Circle((x, y), radius, color='red', fill=False)
                    ax_2d.add_artist(circle)

            for i in range(1, len(median)):
                # go to next point in the stroke
                prev_p0 = np.array(largest_circles[max(i - 2, 0)][0:2])
                this_p0 = np.array(largest_circles[i - 1][0:2])
                this_p1 = np.array(largest_circles[i][0:2]) 
                next_p1 = np.array(largest_circles[min(i + 1, len(median) - 1)][0:2]) 

                v0_magnitude = min(np.linalg.norm(this_p1 - this_p0), np.linalg.norm(this_p0 - prev_p0)) / np.linalg.norm(this_p1 - prev_p0)
                this_v0 = (this_p1 - prev_p0) * v0_magnitude

                v1_magnitude = min(np.linalg.norm(next_p1 - this_p1), np.linalg.norm(this_p1 - this_p0)) / np.linalg.norm(next_p1 - this_p0)
                this_v1 = (next_p1 - this_p1) * v1_magnitude
                    
                # Compute Hermite curve points
                t_values = np.linspace(0, 1, 100)  # Parameter values for the curve
                curve_points = hermite_curve(this_p0, this_v0, this_p1, this_v1, t_values)

                # Plot the Hermite curve
                ax_2d.plot(curve_points[:, 0], curve_points[:, 1], color=color, linewidth=3)


        # Plot the cumulative binary array
        # dilated_binary_array = cumulative_binary_array
        dilated_binary_array = np.logical_not(binary_dilation(np.logical_not(cumulative_binary_array), structure=np.ones((3, 3))))  # Dilate with a 3x3 kernel
        ax_2d.imshow(dilated_binary_array, cmap='gray', extent=[0, 1024, 1024, 0])
        ax_2d.set_xlim(1024, 0)
        ax_2d.set_ylim(0, 1024)
        ax_2d.set_aspect('equal', adjustable='box')
        
        # Redraw the canvas
        canvas_2d.draw()
    
    # Update the 2D plot initially
    update_2d_plot()

    char_plot_label = tk.Label(
        character_plot_frame,
        text="Select a Character to Plot:",
        font=subheader_font
    )
    char_plot_label.grid(row=2, column=0, sticky="w", padx=10, pady=10)

    # Character selection dropdown
    character_var = tk.StringVar(root)
    character_var.set(characters[0])  # Set the default value to the first character
    
    # Configure the style for the Combobox
    root.option_add("*TCombobox*Font", subheader_font)  # Set the font for the dropdown button
    
    character_combobox = ttk.Combobox(
        character_plot_frame,
        textvariable=character_var,
        values=list(characters),
        font=default_font
    )
    character_combobox.grid(row=2, column=1, sticky="ew", padx=10, pady=10)

    # Set the default value
    character_combobox.current(0)  # Set the first character as the default

    # Bind the Combobox selection event
    character_combobox.bind(
        "<<ComboboxSelected>>",
        lambda event: (globals().__setitem__('write_char_index', character_combobox.current()) or update_2d_plot(character_combobox.get()))
    )

    # Fai Chun buttons and textbox
    characters_label = tk.Label(character_plot_frame, text=f"Characters: {characters}", font=subheader_font)
    characters_label.grid(row=3, column=0, columnspan=2, sticky="w", padx=10, pady=10)

    fai_chun_frame = tk.Frame(character_plot_frame)
    fai_chun_frame.grid(row=4, column=0, sticky="nsew", padx=10, pady=10)

    # Set the fai chun font size
    fai_chun_font = tkFont.Font(family="KaiTi", size=48)  # Adjust size as needed

    # Fai Chun Buttons
    # fai_chun_buttons = ["大吉大利", "心想事成", "恭喜發財", "出入平安", "萬事如意"]
    # fai_chun_buttons = ["大吉大利", "春回大地", "心心相印", "佳人映月", "心想事成"]
    fai_chun_buttons = ["大吉大利", "出入平安", "恭喜發財", "佳人映月", "心想事成"]

    # Create the buttons dynamically
    for col, char in enumerate(fai_chun_buttons):
        # Generate the button text by adding \n between each character
        button_text = "\n".join(char)
        tk.Button(
            fai_chun_frame,
            text=button_text,
            command=lambda c=char: update_characters(c),  # Pass the characters as a default argument
            font=fai_chun_font,
            width=2,
            height=5,
            bg='red'
        ).grid(row=1, column=col, padx=10, pady=10)

    def chatgpt(input_festival):
        from openai import AzureOpenAI

        client = AzureOpenAI(
            # api_key= "57b6b16d0ad640c2bd13d8c2d0cafc8a",
            api_key= "ad7fa171618246e2b2e92a40ab6e3ec3",
            api_version="2024-06-01",
            azure_endpoint="https://hkust.azure-api.net",
        )

        response = client.chat.completions.create(
            # model="gpt-35-turbo",
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": """
                 你是一個只能生成四字成語的中文AI助手，每次只能回答四字繁體字。
                 如果用戶要關於 春節   的四字詞語，請回答 大吉大利。
                 如果用戶要關於 清明節 的四字詞語，請回答 春回大地。
                 如果用戶要關於 七夕   的四字詞語，請回答 心心相印。
                 如果用戶要關於 中秋節 的四字詞語，請回答 佳人映月。
                 如果用戶要關於其他四字詞語，請自由回答相關的四字詞語。
                 """},
                {"role": "user", "content": f"幫我寫一個關於{input_festival}的四字詞語。"},
            ],
        )
        print(f"User: {input_festival}")
        update_characters(response.choices[0].message.content)
        print(f"AI: {response.choices[0].message.content}")
        ai_output_label.config(text=f"AI: {response.choices[0].message.content}")

    custom_characters_frame = tk.Frame(character_plot_frame)
    custom_characters_frame.grid(row=4, column=1, sticky="nsew", padx=10, pady=10)
    custom_characters_label = tk.Label(custom_characters_frame, text="Custom Characters:", font=default_font)
    custom_characters_label.grid(row=0, column=0, sticky="w", padx=10, pady=10)  # Align to the left of the frame
    custom_characters_entry = tk.Entry(custom_characters_frame, font=default_font)
    custom_characters_entry.grid(row=1, column=0, sticky="ew", padx=10, pady=10)
    custom_characters_button = tk.Button(custom_characters_frame, text="Enter", command=lambda: update_characters(custom_characters_entry.get()), font=default_font)
    custom_characters_button.grid(row=2, column=0, sticky="ew", padx=10, pady=10)

    if 1:
        ai_frame = tk.Frame(character_plot_frame)
        ai_frame.grid(row=5, column=0, columnspan=2, sticky="nsew", padx=10, pady=10)

        ai_input_label = tk.Label(ai_frame, text="User: 幫我寫一個關於", font=default_font)
        ai_input_label.grid(row=0, column=0, sticky="w", padx=10, pady=10)  # Align to the left of the frame
        ai_input_entry = tk.Entry(ai_frame, font=default_font)
        ai_input_entry.grid(row=0, column=1, sticky="w", padx=10, pady=10)
        ai_input_label = tk.Label(ai_frame, text="的四字詞語。", font=default_font)
        ai_input_label.grid(row=0, column=2, sticky="w", padx=10, pady=10)  # Align to the left of the frame
        ai_input_button = tk.Button(ai_frame, text="Enter", command=lambda: chatgpt(ai_input_entry.get()), font=default_font)
        ai_input_button.grid(row=1, column=0, columnspan=3, sticky="ew", padx=10, pady=10)
        ai_output_label = tk.Label(ai_frame, text="AI: 大吉大利", font=default_font)
        ai_output_label.grid(row=2, column=0, columnspan=3, sticky="w", padx=10, pady=10)  # Align to the left of the frame
    


    # Trajectory plot frame
    trajectory_frame = tk.Frame(root)
    trajectory_frame.grid(row=0, column=2, sticky="nsew")
    
    step_3_label = tk.Label(trajectory_frame, text="Step 3: Ask Robotic Arm to Write", font=header_font)
    step_3_label.grid(row=0, column=0, columnspan=4, sticky="w", padx=10, pady=10)

    # Plot 3D
    plot_3d_frame = tk.Frame(trajectory_frame)
    plot_3d_frame.grid(row=1, column=0, columnspan=4, sticky="nsew")

    fig = plt.figure(figsize=(8, 8))
    ax = fig.add_subplot(111, projection='3d')
    line, = ax.plot([], [], [], 'b-', label='Trajectory')
    point, = ax.plot([], [], [], 'ro')  # Current point
    ax.set_xlim(400, 0)
    ax.set_ylim(-200, 200)
    ax.set_zlim(-100, 300)
    ax.set_xlabel('X')
    ax.set_ylabel('Y')
    ax.set_zlabel('Z')
    ax.set_title('3D Trajectory')
    canvas = FigureCanvasTkAgg(fig, master=plot_3d_frame)
    canvas.get_tk_widget().pack(fill="both", expand=True)

    
    def plot_3d(ax, line, point):
        trajectory = []

        def update(frame):
            global clear_trajectory_flag
            if clear_trajectory_flag:
                # Clear the trajectory if flag is set
                trajectory.clear()
                clear_trajectory_flag = False
            trajectory.append((x, y, z))
            xs, ys, zs = zip(*trajectory)
            line.set_data(xs, ys)
            line.set_3d_properties(zs)
            point.set_data([x], [y])
            point.set_3d_properties([z])
            return line, point

        ani = FuncAnimation(ax.figure, update, frames=np.arange(0, 1, 0.01), interval=10, blit=True)
        return ani

    # Start the animation
    ani = plot_3d(ax, line, point)

    reboot_robotic_arm_button = tk.Button(
        trajectory_frame,
        text="Reboot Robotic Arm",
        command=lambda: globals().__setitem__('reboot_output_json_flag', True),
        font=default_font,
        bg="red",
        fg="white"
    )
    reboot_robotic_arm_button.grid(row=2, column=0, columnspan=2, sticky="ew", padx=10, pady=10)

    clear_trajectory_button = tk.Button(
        trajectory_frame,
        text="Clear Trajectory",
        command=lambda: globals().__setitem__('clear_trajectory_flag', True),
        font=default_font,
        bg="yellow",
        fg="black"
    )
    clear_trajectory_button.grid(row=2, column=2, columnspan=2,sticky="ew", padx=10, pady=10)

    # Mode frame    
    emergency_button = tk.Button(
        trajectory_frame, 
        text="Emergency Stop", 
        command=lambda: globals().__setitem__('is_emergency', True), 
        font=subheader_font,
        bg="red",
        fg="white"
    )
    emergency_button.grid(row=3, column=0, columnspan=4, sticky="nesw", padx=10, pady=10)

    current_mode_label = tk.Label(trajectory_frame, text="Current Mode:", font=subheader_font)
    current_mode_label.grid(row=4, column=0, columnspan=1, sticky="w", padx=10, pady=10)  # Place the label in the grid
    mode_label = tk.Label(trajectory_frame, text="Manual Control", font=subheader_font, bg="black", fg="white")  # Default mode is manual
    mode_label.grid(row=4, column=1, columnspan=3, sticky="ew", padx=10, pady=10)  # Place the mode label in the grid

    manual_control_label = tk.Label(trajectory_frame, text="Manual Control: ", font=default_font)
    manual_control_label.grid(row=5, column=0, sticky="w", padx=10, pady=10)
    manual_mode_button = tk.Button(trajectory_frame, text="Manual Control Mode", command=lambda: update_mode("Manual Control"), font=default_font)
    manual_mode_button.grid(row=5, column=1, columnspan=3, sticky="nesw", padx=10, pady=10)  # Span across 3 columns for better visibility

    reset_label = tk.Label(trajectory_frame, text="Back to Start: ", font=default_font)
    reset_label.grid(row=6, column=0, sticky="w", padx=10, pady=10)
    straight_mode_button = tk.Button(trajectory_frame, text="Straight Line", command=lambda: update_mode("Straight Line back to start"), font=default_font)
    straight_mode_button.grid(row=6, column=1, sticky="nesw", padx=10, pady=10)  # Span across 1 column for better visibility
    hermite_mode_button = tk.Button(trajectory_frame, text="Hermite Curve", command=lambda: update_mode("Hermite Curve back to start"), font=default_font)
    hermite_mode_button.grid(row=6, column=2, columnspan=2, sticky="nesw", padx=10, pady=10)  # Span across 2 columns for better visibility

    character_label = tk.Label(trajectory_frame, text="Write 1 Character: ", font=default_font)
    character_label.grid(row=7, column=0, sticky="w", padx=10, pady=10)
    character_straight_mode_button = tk.Button(trajectory_frame, text="Straight Lines", command=lambda: update_mode("Straight Line write Character"), font=default_font)
    character_straight_mode_button.grid(row=7, column=1, sticky="nesw", padx=10, pady=10) 
    character_mode_button = tk.Button(trajectory_frame, text="2D Splines", command=lambda: update_mode("2D Spline write Character"), font=default_font)
    character_mode_button.grid(row=7, column=2, sticky="nesw", padx=10, pady=10)
    character_3d_mode_button = tk.Button(trajectory_frame, text="3D Splines", command=lambda: update_mode("3D Spline write Character"), font=default_font)
    character_3d_mode_button.grid(row=7, column=3, sticky="nesw", padx=10, pady=10)

    fai_chun_label = tk.Label(trajectory_frame, text="Write Fai Chun: ", font=default_font)
    fai_chun_label.grid(row=8, column=0, sticky="w", padx=10, pady=10)
    word_straight_mode_button = tk.Button(trajectory_frame, text="Straight Lines", command=lambda: update_mode("Straight Line write Fai Chun"), font=default_font)
    word_straight_mode_button.grid(row=8, column=1, sticky="nesw", padx=10, pady=10)
    word_mode_button = tk.Button(trajectory_frame, text="2D Splines", command=lambda: update_mode("2D Spline write Fai Chun"), font=default_font)
    word_mode_button.grid(row=8, column=2, sticky="nesw", padx=10, pady=10)
    word_3d_mode_button = tk.Button(trajectory_frame, text="3D Splines", command=lambda: update_mode("3D Spline write Fai Chun"), font=default_font)
    word_3d_mode_button.grid(row=8, column=3, sticky="nesw", padx=10, pady=10)

    reset_emergency_button = tk.Button(
        trajectory_frame, 
        text="Reset Emergency", 
        command=lambda: globals().__setitem__('is_emergency', False), 
        font=subheader_font,
        bg="yellow",
        fg="black"
    )
    reset_emergency_button.grid(row=9, column=0, columnspan=4, sticky="nesw", padx=10, pady=10)  # Place it below the mode buttons

    def update_labels():
        global x, y, z, paper_height, angle, claw, mode, characters, end_program, image_class, write_char_index
        paper_height_label.config(text=f"Writing Height: {paper_height:.2f}")

        class_label.config(text=f"{image_class}")  # Update the class label based on the camera feed
        
        x_label.config(text=f"X: {x:.2f}")
        y_label.config(text=f"Y: {y:.2f}")
        z_label.config(text=f"Z: {z:.2f}")
        angle_label.config(text=f"Angle: {angle:.2f}")
        claw_label.config(text=f"Claw: {claw:.2f}")
        
        mode_label.config(text=f"{mode}")
        
        # Check if the text in label is equals to characters, if not then update the characters label
        if characters_label.cget("text") != f"Characters: {characters}":
            characters_label.config(text=f"Characters: {characters}")
            if write_char_index >= len(characters):
                write_char_index =  len(characters) - 1
            character_var.set(characters[write_char_index])  # Ensure the dropdown reflects the first character in the list
            update_2d_plot(character_var.get())  # Update the 2D plot for the current character
            character_combobox['values'] = list(characters)  # Update the dropdown options
            character_combobox.set(characters[write_char_index])  # Set the first character as the default

        
        if end_program:
            print("Terminating program through check_end_program()...")
            root.after(0, root.quit)  # Exit the tkinter main loop
        else:
            root.after(20, update_labels)  # Schedule the function to be called again after 20ms

    # Start the label update loop
    update_labels()

    root.mainloop()  # Start the tkinter main loop
    
    print("UI thread terminated.")  # This will print when the tkinter main loop exits

# Main program
if __name__ == "__main__":
    # Create threads for background tasks
    thread = threading.Thread(target=main_control_thread)
    thread2 = threading.Thread(target=output_json)
    thread3 = threading.Thread(target=keyboard_input)
    thread4 = threading.Thread(target=update_camera_feed)
    thread.start()
    thread2.start()
    thread3.start()
    thread4.start()

    # Start the UI in the main thread
    create_ui()

    # Wait for threads to finish
    thread.join()
    thread2.join()
    thread3.join()
    thread4.join()

    print("Program terminated.")