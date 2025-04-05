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
import traceback
from scipy.ndimage import distance_transform_edt
import svgpathtools

import cv2
import tensorflow as tf
from PIL import Image, ImageTk

import os
from datetime import datetime

# Ensure the 'image' directory exists
if not os.path.exists('image'):
    os.makedirs('image')

take_picture = False  # Global flag to signal taking a picture

clear_trajectory_flag = False  # Global flag to clear the trajectory list
reboot_output_json_flag = False  # Global flag to signal rebooting the output JSON thread
reboot_camera_feed_flag = False  # Global flag to signal rebooting the camera feed thread

# Load the trained model
model = tf.keras.models.load_model('best_model.h5')

# Class labels
class_labels = ['maobi_off_paper', 'maobi_on_paper', 'no_maobi']
class_label = 'no_maobi'

end_program = False
is_emergency = False

mode = "manual"
mode_init_do_once = False
characters = '大吉大利' # '出入平安' '恭喜發財' '大吉大利' '萬事如意' '心想事成' '步步高升' '財源廣進' '福如東海' '壽比南山' '年年有餘' '笑口常開' '吉祥如意' '龍馬精神' '青春常駐' '福壽雙全' '福星高照' '福祿雙全' '福祿壽喜' '福祿壽星' '福祿壽禧'

x = 277.5104065
y = -13.75
z = 276.5822754
angle = 90
claw = 250

paper_height = 73
PEN_LIFT_VELOCITY = 200
PEN_SPEED = 1.0
STRAIGHT_PEN_SPEED = 0.5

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
            ser = serial.Serial("COM4", 115200)  # Change "COM3" to your actual port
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
                ser = serial.Serial("COM4", 115200)  # Change "COM3" to your actual port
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
    if mode == "character_test" or mode == "words_test": 
        return
    global characters
    characters = new_characters

def keyboard_input():
    global x, y, z, paper_height, angle, claw, is_emergency, end_program, take_picture, root
    try:
        while True:
            if keyboard.is_pressed(' '):
                is_emergency = True
                update_mode("manual")
            if keyboard.is_pressed('\b'):
                is_emergency = False

            if keyboard.is_pressed('esc'):
                end_program = True
                # root.after(0, root.quit)
                break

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
                update_mode("manual")
            if keyboard.is_pressed('2'):
                update_mode("hermite_test")
            if keyboard.is_pressed('3'):
                update_mode("character_test")
            if keyboard.is_pressed('4'):
                update_mode("words_test")
            if keyboard.is_pressed('5'):
                update_mode("paper_height_calibration")
            if keyboard.is_pressed('6'):
                update_mode("character_3d_test")
            if keyboard.is_pressed('7'):
                update_mode("words_3d_test")
            if keyboard.is_pressed('8'):
                update_mode("straight_line_test")
            if keyboard.is_pressed('9'):
                update_mode("character_straight_test")
            if keyboard.is_pressed('0'):
                update_mode("words_straight_test")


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
        straight_line_state = 'moving' # 'lift up' 'moving' 'put down' 'writing'

                    
        character = '大' ## 大吉大利
        char_x = 250
        char_y = 0

        path_length = 0
        delay = 0
        DELAY = 20
        STRAIGHT_DELAY = 50
        LIFT_UP_HEIGHT = 50

        # Function to create a binary array from SVG stroke
        def create_binary_array(stroke):
            binary_array = np.zeros((1024, 1024), dtype=np.uint8)
            
            path = svgpathtools.parse_path(stroke)
            for segment in path:
                for t in np.linspace(0, 1, num=100):
                    point = segment.point(t)
                    x = (1024 - np.clip(point.real, 0, 1024)).astype(int)
                    y = (np.clip(point.imag, -124, 900) + 124).astype(int)
                    binary_array[y, x] = 1

            return binary_array

        # Function to find the largest fitting circle
        def largest_fitting_circle(binary_array, points):
            distance_transform = distance_transform_edt(binary_array == 0)
            largest_circles = []
            
            for point in points:
                y, x = point[1], point[0]
                if 0 <= y < distance_transform.shape[0] and 0 <= x < distance_transform.shape[1]:
                    radius = distance_transform[y, x]
                    largest_circles.append([point[0], point[1], radius])
            
            return largest_circles

        def find_strokes(character, graphics_data, char_x, char_y, size=100):
            global paper_height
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
                        processed_stroke = largest_fitting_circle(binary_array, median_points)

                        # Append the processed stroke data
                        processed_stroke = [[
                            float(point[0]) / 1024 * size + char_x, 
                            float(point[1]) / 1024 * size + char_y, 
                            paper_height + (20 - float(point[2])) / 4 # point[2]: average 20, min 0 max 60
                        ] for point in processed_stroke]
                        
                        output_strokes.append(processed_stroke)
                    return output_strokes
            return None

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
            nonlocal strokes, stroke_index, median_index, graphics_data, delay
            strokes = find_strokes(_character, graphics_data, _char_x, _char_y)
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
            nonlocal strokes, stroke_index, median_index, graphics_data, delay
            global is_on_paper
            strokes = find_strokes(_character, graphics_data, _char_x, _char_y)
            if strokes is None:
                print(f"Character '{_character}' not found in graphics data.")
                return False

            stroke_index = 0
            median_index = 0

            hermite_curve_init(
                [x, y, z] if _temp_p0 is None else _temp_p0,  # Use provided temp p0 if available
                [0, 0, PEN_LIFT_VELOCITY] if _temp_v0 is None else _temp_v0,  # Use provided temp v0 if available
                strokes[stroke_index][median_index],
                [0, 0, -PEN_LIFT_VELOCITY]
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
                        this_v0 = normalized_last_v1 * PEN_LIFT_VELOCITY
                        # this_v0[2] = PEN_LIFT_VELOCITY
                        
                        return True, strokes[len(strokes)-1][len(strokes[len(strokes)-1]) - 1], this_v0
                    else:
                        # lift up and go to next stroke
                        last_v1 = np.array(strokes[stroke_index-1][len(strokes[stroke_index-1]) - 1]) - np.array(strokes[stroke_index-1][len(strokes[stroke_index-1]) - 2])
                        last_v1 = last_v1 / np.linalg.norm(last_v1) * PEN_LIFT_VELOCITY
                        hermite_curve_init(
                            strokes[stroke_index-1][len(strokes[stroke_index-1]) - 1],
                            last_v1.tolist(),
                            strokes[stroke_index][median_index],
                            [0, 0, -PEN_LIFT_VELOCITY]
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
            nonlocal strokes, stroke_index, median_index, graphics_data, delay, straight_line_state
            strokes = find_strokes(_character, graphics_data, _char_x, _char_y)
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
                    if median_index == len(strokes[stroke_index]) - 1:
                        delay = STRAIGHT_DELAY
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

                if hermite_curve_run(): # if the curve is finished
                    update_mode("manual")
            elif mode == "straight_line_test":
                if mode_init_do_once:
                    mode_init_do_once = False
                    straight_line_init()

                if straight_line_run(): # if the straight line is finished
                    update_mode("manual")
            elif mode == "character_test":
                if mode_init_do_once:
                    mode_init_do_once = False
                    character = characters[0]
                    if not character_init(character, char_x, char_y):
                        update_mode("manual")
                        time.sleep(0.02)
                        continue

                if character_run(): # if the character is finished
                    # final lift up the pen from paper
                    mode = "hermite_test"
                    hermite_curve_init(
                        [x, y, z],
                        [0, 0, 250],
                        [277.5104065, -13.75, 276.5822754],
                        [0, 0, 0]
                    )
                    time.sleep(0.02)
                    continue
            elif mode == "character_3d_test":
                if mode_init_do_once:
                    mode_init_do_once = False
                    character = characters[0]
                    if not character_3d_init(character, char_x, char_y):
                        update_mode("manual")
                        time.sleep(0.02)
                        continue
                
                finished_char, temp_p0, temp_v0 = character_3d_run()
                if finished_char: # if the character is finished
                    # final lift up the pen from paper
                    mode = "hermite_test"
                    hermite_curve_init(
                        [x, y, z],
                        [0, 0, 250],
                        [277.5104065, -13.75, 276.5822754],
                        [0, 0, 0]
                    )
                    time.sleep(0.02)
                    continue
            elif mode == 'character_straight_test':
                if mode_init_do_once:
                    mode_init_do_once = False
                    character = characters[0]
                    if not character_straight_init(character, char_x, char_y):
                        update_mode("manual")
                        time.sleep(0.02)
                        continue

                if character_straight_run(): # if the character is finished
                    mode = "straight_line_test"
                    straight_line_init(
                        [x, y, z],
                        [x, y, paper_height + LIFT_UP_HEIGHT]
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

                if character_run(): # if the character is finished
                    character_index += 1 # go to next character
                    if character_index >= len(characters): # if finish writing all characters
                        # final lift up the pen from paper
                        mode = "hermite_test"
                        hermite_curve_init(
                            [x, y, z],
                            [0, 0, 250],
                            [277.5104065, -13.75, 276.5822754],
                            [0, 0, 0]
                        )
                        time.sleep(0.02)
                        continue
                    
                    character = characters[character_index]
                    char_x = 250
                    char_y -= 90
                    
                    if not character_init(character, char_x, char_y):
                        update_mode("manual")
                        time.sleep(0.02)
                        continue
            elif mode == "words_3d_test":
                if mode_init_do_once:
                    mode_init_do_once = False
                    character_index = 0
                    character = characters[character_index]

                    char_x = 250
                    char_y = 50 

                    if not character_3d_init(character, char_x, char_y):
                        update_mode("manual")
                        time.sleep(0.02)
                        continue

                finished_char, temp_p0, temp_v0 = character_3d_run()
                if finished_char: # if the character is finished
                    character_index += 1 # go to next character
                    if character_index >= len(characters): # if finish writing all characters
                        # final lift up the pen from paper
                        mode = "hermite_test"
                        hermite_curve_init(
                            [x, y, z],
                            [0, 0, 250],
                            [277.5104065, -13.75, 276.5822754],
                            [0, 0, 0]
                        )
                        continue
                    
                    character = characters[character_index]
                    char_x = 250
                    char_y -= 90
                    
                    if not character_3d_init(character, char_x, char_y, temp_p0, temp_v0):
                        update_mode("manual")
                        continue
            elif mode == "words_straight_test":
                if mode_init_do_once:
                    mode_init_do_once = False
                    character_index = 0
                    character = characters[character_index]

                    char_x = 250
                    char_y = 50 

                    if not character_straight_init(character, char_x, char_y):
                        update_mode("manual")
                        time.sleep(0.02)
                        continue

                if character_straight_run(): # if the character is finished
                    character_index += 1 # go to next character
                    if character_index >= len(characters):
                        mode = "straight_line_test"
                        straight_line_init(
                            [x, y, z],
                            [x, y, paper_height + LIFT_UP_HEIGHT]
                        )
                        time.sleep(0.02)
                        continue
                    
                    character = characters[character_index]
                    char_x = 250
                    char_y -= 90

                    if not character_straight_init(character, char_x, char_y):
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
                        z -= 0.3
                    else:
                        z -= 0.1
                        
                    if class_label == 'maobi_on_paper':
                        calibration_stage = 2
                        delay = 100

                    if z <= 20:
                        z = 20
                        update_mode("manual")
                elif calibration_stage == 2:
                    if delay > 0:
                        delay -= 1
                    else:
                        calibration_stage = 3
                elif calibration_stage == 3:
                    z += 0.3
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

def update_camera_feed():
    global end_program, class_label, img_tk, take_picture, reboot_camera_feed_flag
    
    # Start capturing from the USB camera
    cap = cv2.VideoCapture(0)
    while True:
        if end_program:
            break

        if reboot_camera_feed_flag:
            reboot_camera_feed_flag = False
            print("rebooting USB camera thread...")
            cap.release()
            time.sleep(1)
            cap = cv2.VideoCapture(0)
            continue
        
        if not cap.isOpened():
            print("Error: Could not open USB camera.")
            cap.release()
            time.sleep(1)
            cap = cv2.VideoCapture(0)
            continue

        ret, frame = cap.read()
        if not ret:
            print("Error: Could not read frame.")
            cap.release()
            time.sleep(1)
            cap = cv2.VideoCapture(0)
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
        class_label = class_labels[class_index]

        # Display the label on the frame
        cv2.putText(frame, f'Class: {class_label}', (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)

        # Convert the frame to a format suitable for tkinter
        frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        try:
            img_tk = ImageTk.PhotoImage(image=Image.fromarray(frame))
        except:
            if end_program:
                break
    
    # Release the camera and close the window
    cap.release()
    print("Camera feed thread terminated.")

def create_ui():
    global camera_feed, root, img_tk
    root = tk.Tk()
    root.title("Chinese Calligraphy Robot")
    root.geometry("2400x1500")  # Set the initial size of the window

    # Set the default font size
    default_font = tkFont.nametofont("TkDefaultFont")
    default_font.configure(size=24)

    # Create a 2x2 grid layout
    root.grid_rowconfigure(0, weight=1)
    root.grid_rowconfigure(1, weight=1)
    root.grid_columnconfigure(0, weight=1)
    root.grid_columnconfigure(1, weight=2)

    # Camera feed placeholder
    img_tk = ImageTk.PhotoImage(image=Image.new('RGB', (640, 480), (0, 0, 0))) # Create a black image to display initially
    camera_feed = tk.Label(root, text="Camera Feed", bg="black", fg="white", font=default_font, width=640, height=480)
    camera_feed.grid(row=0, column=0, sticky="nsew")

    # Plot 3D
    plot_frame = tk.Frame(root)
    plot_frame.grid(row=0, column=1, sticky="nsew")
    fig = plt.figure(figsize=(10, 8))
    ax = fig.add_subplot(111, projection='3d')
    line, = ax.plot([], [], [], 'b-', label='Hermite Curve')
    point, = ax.plot([], [], [], 'ro')  # Current point
    ax.set_xlim(400, 0)
    ax.set_ylim(-200, 200)
    ax.set_zlim(-100, 300)
    ax.set_xlabel('X')
    ax.set_ylabel('Y')
    ax.set_zlabel('Z')
    ax.set_title('3D Hermite Curve')
    canvas = FigureCanvasTkAgg(fig, master=plot_frame)
    canvas.get_tk_widget().pack(fill="both", expand=True)

    # Basic buttons
    button_frame = tk.Frame(root)
    button_frame.grid(row=1, column=0, sticky="nsew")

    def emergency():
        global is_emergency
        is_emergency = True

    def reset_emergency():
        global is_emergency
        is_emergency = False

    emergency_button = tk.Button(button_frame, text="Emergency", command=lambda: emergency(), font=default_font)
    emergency_button.pack(fill="x")

    # Mode frame
    mode_frame = tk.Frame(button_frame)
    mode_frame.pack(fill="x")

    mode_label = tk.Label(mode_frame, text="Mode: manual", font=default_font)
    mode_label.grid(row=0, column=0, columnspan=7)

    manual_mode_button = tk.Button(mode_frame, text="Manual", command=lambda: update_mode("manual"), font=default_font)
    manual_mode_button.grid(row=1, column=0)
    hermite_mode_button = tk.Button(mode_frame, text="Hermite", command=lambda: update_mode("hermite_test"), font=default_font)
    hermite_mode_button.grid(row=1, column=1)
    character_mode_button = tk.Button(mode_frame, text="Character", command=lambda: update_mode("character_test"), font=default_font)
    character_mode_button.grid(row=1, column=2)
    word_mode_button = tk.Button(mode_frame, text="Fai Chun", command=lambda: update_mode("words_test"), font=default_font)
    word_mode_button.grid(row=1, column=3)
    calibration_button = tk.Button(mode_frame, text="Calibrate", command=lambda: update_mode("paper_height_calibration"), font=default_font)
    calibration_button.grid(row=1, column=4)
    character_3d_mode_button = tk.Button(mode_frame, text="Character 3D", command=lambda: update_mode("character_3d_test"), font=default_font)
    character_3d_mode_button.grid(row=1, column=5)
    word_3d_mode_button = tk.Button(mode_frame, text="Fai Chun 3D", command=lambda: update_mode("words_3d_test"), font=default_font)
    word_3d_mode_button.grid(row=1, column=6)

    # XYZ and angle control buttons
    control_frame = tk.Frame(button_frame)
    control_frame.pack(fill="x")

    def start_update(var_name, delta):
        if var_name != 'paper_height':
            update_mode("manual")
        def update():
            global x, y, z, paper_height, angle, claw, end_program
            if var_name == 'x':
                x += delta
            elif var_name == 'y':
                y += delta
            elif var_name == 'z':
                z += delta
            elif var_name == 'paper_height':
                paper_height += delta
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

    holding = {'x': False, 'y': False, 'z': False, 'paper_height': False, 'angle': False, 'claw': False}

    def create_button(frame, text, var_name, delta, row, column):
        button = tk.Button(frame, text=text, font=default_font)
        button.grid(row=row, column=column)
        button.bind("<ButtonPress>", lambda event: start_update(var_name, delta))
        button.bind("<ButtonRelease>", lambda event: stop_update(var_name))

    create_button(control_frame, "X+", 'x', 1, 0, 0)
    x_label = tk.Label(control_frame, text=f"X: {x:.2f}", font=default_font)
    x_label.grid(row=0, column=1)
    create_button(control_frame, "X-", 'x', -1, 0, 2)

    create_button(control_frame, "Y+", 'y', 1, 1, 0)
    y_label = tk.Label(control_frame, text=f"Y: {y:.2f}", font=default_font)
    y_label.grid(row=1, column=1)
    create_button(control_frame, "Y-", 'y', -1, 1, 2)

    create_button(control_frame, "Z+", 'z', 1, 2, 0)
    z_label = tk.Label(control_frame, text=f"Z: {z:.2f}", font=default_font)
    z_label.grid(row=2, column=1)
    create_button(control_frame, "Z-", 'z', -1, 2, 2)

    create_button(control_frame, "Height+", 'paper_height', 0.1, 3, 0)
    paper_height_label = tk.Label(control_frame, text=f"Paper Height: {paper_height:.2f}", font=default_font)
    paper_height_label.grid(row=3, column=1)
    create_button(control_frame, "Height-", 'paper_height', -0.1, 3, 2)

    create_button(control_frame, "Angle+", 'angle', 0.3, 4, 0)
    angle_label = tk.Label(control_frame, text=f"Angle: {angle:.2f}", font=default_font)
    angle_label.grid(row=4, column=1)
    create_button(control_frame, "Angle-", 'angle', -0.3, 4, 2)

    create_button(control_frame, "Claw Open", 'claw', -0.5, 5, 0)
    claw_label = tk.Label(control_frame, text=f"Claw: {claw:.2f}", font=default_font)
    claw_label.grid(row=5, column=1)
    create_button(control_frame, "Claw Close", 'claw', 0.5, 5, 2)
    
    reset_emergency_button = tk.Button(button_frame, text="Reset Emergency", command=lambda: reset_emergency(), font=default_font)
    reset_emergency_button.pack(fill="x")

    # Fai Chun buttons and textbox
    fai_chun_frame = tk.Frame(root)
    fai_chun_frame.grid(row=1, column=1, sticky="nsew")

    characters_label = tk.Label(fai_chun_frame, text=f"Characters: {characters}", font=default_font)
    characters_label.grid(row=0, column=0, columnspan=5, sticky="w")

    # Set the fai chun font size
    fai_chun_font = tkFont.Font(family="KaiTi", size=48)  # Adjust size as needed

    # Update the buttons here with appropriate width and height
    tk.Button(fai_chun_frame, text="出\n入\n平\n安", command=lambda: update_characters('出入平安'), font=fai_chun_font, width=2, height=5, bg='red').grid(row=1, column=0, padx=10, pady=10)
    tk.Button(fai_chun_frame, text="恭\n喜\n發\n財", command=lambda: update_characters('恭喜發財'), font=fai_chun_font, width=2, height=5, bg='red').grid(row=1, column=1, padx=10, pady=10)
    tk.Button(fai_chun_frame, text="大\n吉\n大\n利", command=lambda: update_characters('大吉大利'), font=fai_chun_font, width=2, height=5, bg='red').grid(row=1, column=2, padx=10, pady=10)
    tk.Button(fai_chun_frame, text="萬\n事\n如\n意", command=lambda: update_characters('萬事如意'), font=fai_chun_font, width=2, height=5, bg='red').grid(row=1, column=3, padx=10, pady=10)
    tk.Button(fai_chun_frame, text="心\n想\n事\n成", command=lambda: update_characters('心想事成'), font=fai_chun_font, width=2, height=5, bg='red').grid(row=1, column=4, padx=10, pady=10)

    custom_characters_label = tk.Label(fai_chun_frame, text="Custom Characters:", font=default_font)
    custom_characters_label.grid(row=2, column=0, columnspan=5)
    custom_characters_entry = tk.Entry(fai_chun_frame, font=default_font)
    custom_characters_entry.grid(row=3, column=0, columnspan=5)
    custom_characters_button = tk.Button(fai_chun_frame, text="Enter", command=lambda: update_characters(custom_characters_entry.get()), font=default_font)
    custom_characters_button.grid(row=4, column=0, columnspan=5)

    def update_labels():
        global x, y, z, paper_height, angle, claw, mode, characters, end_program
        x_label.config(text=f"X: {x:.2f}")
        y_label.config(text=f"Y: {y:.2f}")
        z_label.config(text=f"Z: {z:.2f}")
        paper_height_label.config(text=f"Height: {paper_height:.2f}")
        angle_label.config(text=f"Angle: {angle:.2f}")
        claw_label.config(text=f"Claw: {claw:.2f}")
        mode_label.config(text=f"Mode: {mode}")
        characters_label.config(text=f"Characters: {characters}")
        if not end_program:
            root.after(20, update_labels)  # Schedule the function to be called again after 20ms

    # Start the label update loop
    update_labels()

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

    def update_camera_feed_gui():
        global img_tk, root, end_program
        # Update the label with the new image
        camera_feed.config(image=img_tk)
        camera_feed.image = img_tk

        # Schedule the function to be called again after 20ms
        if not end_program:
            root.after(20, update_camera_feed_gui)

    # Start the camera feed update loop
    update_camera_feed_gui()

    def check_end_program():
        """Periodically check if the program should terminate."""
        if end_program:
            print("Terminating program through ESC...")
            root.after(0, root.quit)  # Exit the tkinter main loop
        else:
            root.after(100, check_end_program)  # Check again after 100ms

    # Start the end program check loop
    check_end_program()

    try:
        root.mainloop()  # Start the tkinter main loop
    except KeyboardInterrupt:
        signal_handler(None, None)  # Handle Ctrl+C during the main loop


import signal

# Signal handler for clean termination
def signal_handler(sig, frame):
    global end_program, root
    print("Terminating program... abc")
    end_program = True  # Signal all threads to stop
    if root:
        root.after(0, root.quit)  # Exit the tkinter main loop

# Register the signal handler for Ctrl+C
signal.signal(signal.SIGINT, signal_handler)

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