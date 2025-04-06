import json
import keyboard
import threading
import time
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
import traceback
from scipy.ndimage import distance_transform_edt
import svgpathtools

clear_trajectory_flag = False  # Global flag to clear the trajectory list
stop_updating_plot_flag = False  # Global flag to stop updating the plot in the animation

end_program = False
is_emergency = False

mode = "Manual Control"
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
STRAIGHT_PEN_SPEED = 1.0
is_on_paper = False  # Global variable to indicate whether the pen is on the paper

def update_mode(new_mode):
    global mode, mode_init_do_once
    mode = new_mode
    mode_init_do_once = True

def update_characters(new_characters):
    if mode == "2D Spline write Character" or mode == "2D Spline write Fai Chun": 
        return
    global characters
    characters = new_characters

def keyboard_input():
    global x, y, z, paper_height, angle, claw, is_emergency, end_program, take_picture, root
    try:
        while True:
            if keyboard.is_pressed(' '):
                is_emergency = True
                update_mode("Manual Control")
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

            if keyboard.is_pressed('f12'):
                global stop_updating_plot_flag
                stop_updating_plot_flag = True


            if keyboard.is_pressed('1'):
                update_mode("Manual Control")
            if keyboard.is_pressed('2'):
                update_mode("Hermite Curve back to start")
            if keyboard.is_pressed('3'):
                update_mode("2D Spline write Character")
            if keyboard.is_pressed('4'):
                update_mode("2D Spline write Fai Chun")
            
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
    global x, y, z, paper_height, angle, claw, is_emergency, end_program, mode, mode_init_do_once, characters, is_on_paper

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
        DELAY = 1
        STRAIGHT_DELAY = 1
        LIFT_UP_HEIGHT = 50
        LIFT_UP_3D_HEIGHT = 50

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
            global is_on_paper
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
            is_on_paper = False
            delay = DELAY
            return True
        
        # return True if the character is finished
        def character_run():
            nonlocal strokes, stroke_index, median_index, delay
            global is_on_paper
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
                        is_on_paper = False
                        return True
                    else:
                        # lift up and go to next stroke
                        hermite_curve_init(
                            [strokes[stroke_index-1][len(strokes[stroke_index-1]) - 1][0], strokes[stroke_index-1][len(strokes[stroke_index-1]) - 1][1], paper_height],
                            [0, 0, PEN_LIFT_VELOCITY],
                            [strokes[stroke_index][median_index][0], strokes[stroke_index][median_index][1], paper_height],
                            [0, 0, -PEN_LIFT_VELOCITY]
                        )
                        is_on_paper = False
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
                    is_on_paper = True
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
        
        # return True if the character is finished
        def character_3d_run():
            nonlocal strokes, stroke_index, median_index, delay
            global is_on_paper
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
                        
                        is_on_paper = False
                        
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
                        is_on_paper = False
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
                    is_on_paper = True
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
            global is_on_paper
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
                is_on_paper = False
            else:
                straight_line_init(
                    [x, y, z],
                    [strokes[stroke_index][median_index][0], strokes[stroke_index][median_index][1], paper_height + LIFT_UP_HEIGHT]
                )
                straight_line_state = 'moving'
                is_on_paper = False

            delay = STRAIGHT_DELAY
            return True
        
        # return True if the character is finished
        def character_straight_run():
            nonlocal strokes, stroke_index, median_index, delay, straight_line_state
            global is_on_paper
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
                    is_on_paper = False
                    delay = STRAIGHT_DELAY
                    return False
                elif straight_line_state == 'moving':
                    straight_line_state = 'put down'
                    straight_line_init(
                        [x, y, z],
                        [strokes[stroke_index][median_index][0], strokes[stroke_index][median_index][1], paper_height]
                    )
                    is_on_paper = False
                    delay = STRAIGHT_DELAY
                    return False
                elif straight_line_state == 'put down':
                    straight_line_state = 'writing'
                    is_on_paper = True

                median_index += 1
                if median_index >= len(strokes[stroke_index]):
                    median_index = 0
                    stroke_index += 1
                    if stroke_index >= len(strokes):
                        # if finish writing this character:
                        is_on_paper = False
                        return True
                    else:
                        # lift up and go to next stroke
                        straight_line_init(
                            [x, y, z],
                            [x, y, paper_height + LIFT_UP_HEIGHT]
                        )
                        straight_line_state = 'lift up'
                        is_on_paper = False
                        delay = STRAIGHT_DELAY
                else:
                    # go to next point in the stroke
                    straight_line_init(
                        [strokes[stroke_index][median_index - 1][0], strokes[stroke_index][median_index - 1][1], paper_height],
                        [strokes[stroke_index][median_index][0], strokes[stroke_index][median_index][1], paper_height]
                    )
                    straight_line_state = 'writing'
                    is_on_paper = True
                    if median_index == len(strokes[stroke_index]) - 1:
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
                    character = characters[0]
                    if not character_init(character, char_x, char_y):
                        update_mode("Manual Control")
                        continue

                if character_run(): # if the character is finished
                    # final lift up the pen from paper
                    mode = "Hermite Curve back to start"
                    hermite_curve_init(
                        [x, y, z],
                        [0, 0, 250],
                        [277.5104065, -13.75, 276.5822754],
                        [0, 0, 0]
                    )
                    continue
            elif mode == "3D Spline write Character":
                if mode_init_do_once:
                    mode_init_do_once = False
                    character = characters[0]
                    if not character_3d_init(character, char_x, char_y):
                        update_mode("Manual Control")
                        continue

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
                    continue
            elif mode == 'character_straight_test':
                if mode_init_do_once:
                    mode_init_do_once = False
                    character = characters[0]
                    if not character_straight_init(character, char_x, char_y):
                        update_mode("Manual Control")
                        continue

                if character_straight_run(): # if the character is finished
                    mode = "Straight Line back to start"
                    straight_line_init(
                        [x, y, z],
                        [x, y, paper_height + LIFT_UP_HEIGHT]
                    )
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
                        continue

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
                        continue
                    
                    character = characters[character_index]
                    char_x = 250
                    char_y -= 90
                    
                    if not character_init(character, char_x, char_y):
                        update_mode("Manual Control")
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
                        continue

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
                        continue

                if character_straight_run(): # if the character is finished
                    character_index += 1 # go to next character
                    if character_index >= len(characters):
                        mode = "Straight Line back to start"
                        straight_line_init(
                            [x, y, z],
                            [x, y, paper_height + LIFT_UP_HEIGHT]
                        )
                        continue
                    
                    character = characters[character_index]
                    char_x = 250
                    char_y -= 90

                    if not character_straight_init(character, char_x, char_y):
                        update_mode("Manual Control")
                        continue
            time.sleep(0.01)  # Sleep to prevent busy waiting and reduce CPU usage


        print("Main control thread terminated.")

    except Exception as e:
        print(e)
        traceback.print_exc()
        is_emergency = True
        end_program = True

def plot_3d():
    """Plot the 3D graph and update it in real-time."""
    global x, y, z, end_program, is_on_paper

    fig = plt.figure()
    ax = fig.add_subplot(111, projection='3d')
    point, = ax.plot([], [], [], 'ro', label='Current Point')  # Current point

    ax.set_xlim(400, 0)
    ax.set_ylim(-200, 200)
    ax.set_zlim(-100, 300)
    ax.set_xlabel('X')
    ax.set_ylabel('Y')
    ax.set_zlabel('Z')
    ax.legend()

    trajectory = [[]]  # List of lists of points
    colors = ['r']  # List of colors corresponding to each list of points
    last_is_on_paper = is_on_paper  # Track the last state of is_on_paper

    def update(frame):
        if end_program:
            plt.close(fig)
            return point
        
        global stop_updating_plot_flag
        if stop_updating_plot_flag:
            return point

        global clear_trajectory_flag
        if clear_trajectory_flag:
            # Clear the trajectory and colors if the flag is set
            trajectory.clear()
            trajectory.append([])  # Start a new empty list of points
            colors.clear()
            if is_on_paper:
                colors.append('k')
            else:
                colors.append('r')
            clear_trajectory_flag = False

        # Check if is_on_paper has toggled
        nonlocal last_is_on_paper
        if is_on_paper != last_is_on_paper:
            # Start a new list of points whenever is_on_paper toggles
            trajectory.append([])
            colors.append('k' if is_on_paper else 'r')
            last_is_on_paper = is_on_paper

        # Append the current position to the latest list of points
        trajectory[-1].append((x, y, z))

        # Clear the plot and redraw all segments
        ax.cla()
        ax.set_xlim(400, 0)
        ax.set_ylim(-200, 200)
        ax.set_zlim(-100, 300)
        ax.set_xlabel('X')
        ax.set_ylabel('Y')
        ax.set_zlabel('Z')

        for points, color in zip(trajectory, colors):
            if len(points) > 1:
                xs, ys, zs = zip(*points)
                ax.plot(xs, ys, zs, color=color)

        # Update the current point
        point.set_data([x], [y])
        point.set_3d_properties([z])

        return point

    ani = FuncAnimation(fig, update, interval=0.01, blit=False)
    plt.show()

# Main program
if __name__ == "__main__":
    # Create threads for background tasks
    thread = threading.Thread(target=main_control_thread)
    thread3 = threading.Thread(target=keyboard_input)
    thread.start()
    thread3.start()

    # Start the UI in the main thread
    plot_3d()

    # Wait for threads to finish
    thread.join()
    thread3.join()

    print("Program terminated.")