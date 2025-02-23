import json
import keyboard
import threading
import time
import numpy as np

import serial
import serial.tools.list_ports

end_program = False
is_emergency = False

mode = "manual"

x = 277.5104065
y = -13.75
z = 276.5822754
angle = 90
claw = 180

PAPER_HEIGHT = 100
PEN_LIFT_VELOCITY = 200
PEN_SPEED = 0.5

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
            ser = serial.Serial("COM4", 115200)  # Change "COM3" to your actual port
        except:
            print('Error, cannot connect to Serial port')
            no_serial_connection = True
    
    while True:
        if end_program:
            break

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
        
        print(data)

        if not no_serial_connection:
            ser.write(data.encode())
        time.sleep(0.02)

def find_strokes(character, graphics_data, char_x, char_y):
    """Find the strokes for the given character in the graphics data."""
    for entry in graphics_data:
        if entry['character'] == character:
            strokes = [[[100-(float(point[0])/1024*100) + char_x, 
                                  float(point[1] + 124)/1024*100 + char_y
                                  ] for point in stroke] for stroke in entry['medians']]
            return strokes
    return None
    
def keyboard_input():
    global x, y, z, angle, claw, is_emergency, end_program, mode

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

        characters = '大吉大利' # '出入平安' '恭喜發財' '大吉大利' '萬事如意' '心想事成' '步步高升' '財源廣進' '福如東海' '壽比南山' '年年有餘' '笑口常開' '吉祥如意' '龍馬精神' '青春常駐' '福壽雙全' '福星高照' '福祿雙全' '福祿壽喜' '福祿壽星' '福祿壽禧'
                    
        character = '大' ## 大吉大利
        char_x = 250
        char_y = 0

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
            nonlocal strokes, stroke_index, median_index
            strokes = find_strokes(_character, graphics_data, _char_x, _char_y)
            if strokes is None:
                return False

            stroke_index = 0
            median_index = 0

            hermite_curve_init(
                [x, y, z],
                [0, 0, PEN_LIFT_VELOCITY],
                [strokes[stroke_index][median_index][0], strokes[stroke_index][median_index][1], PAPER_HEIGHT],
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
                            [strokes[stroke_index][median_index][0], strokes[stroke_index][median_index][1], PAPER_HEIGHT],
                            [0, 0, -PEN_LIFT_VELOCITY]
                        )
                else:
                    # go to next point in the stroke
                    hermite_curve_init(
                        [strokes[stroke_index][median_index - 1][0], strokes[stroke_index][median_index - 1][1], PAPER_HEIGHT],
                        [strokes[stroke_index][median_index][0] - strokes[stroke_index][max(median_index - 2, 0)][0], strokes[stroke_index][median_index][1] - strokes[stroke_index][max(median_index - 2, 0)][1], 0],
                        [strokes[stroke_index][median_index][0], strokes[stroke_index][median_index][1], PAPER_HEIGHT],
                        [strokes[stroke_index][min(median_index + 1, len(strokes[stroke_index]) - 1)][0] - strokes[stroke_index][median_index - 1][0], strokes[stroke_index][min(median_index + 1, len(strokes[stroke_index]) - 1)][1] - strokes[stroke_index][median_index - 1][1], 0]
                    )
            return False

        while True:
            if keyboard.is_pressed(' '):
                is_emergency = True
                mode = "manual"
            if keyboard.is_pressed('\b'):
                is_emergency = False

            if keyboard.is_pressed('esc'):
                end_program = True
                break

            if keyboard.is_pressed('1'):
                mode = "manual"
            if keyboard.is_pressed('2'):
                if mode != "hermite_test":
                    hermite_curve_init()
                mode = "hermite_test"
            if keyboard.is_pressed('3'):
                if mode != "character_test":
                    if not character_init(character, char_x, char_y):
                        mode = "manual"
                        time.sleep(0.02)
                        continue
                mode = "character_test"
            if keyboard.is_pressed('4'):
                if mode != "words_test":
                    character_index = 0
                    character = characters[character_index]

                    char_x = 250
                    char_y = 50 

                    if not character_init(character, char_x, char_y):
                        mode = "manual"
                        time.sleep(0.02)
                        continue
                mode = "words_test"
            
            if mode == "manual":
                if keyboard.is_pressed('w'):
                    x += 1
                if keyboard.is_pressed('s'):
                    x -= 1
                if keyboard.is_pressed('a'):
                    y += 1
                if keyboard.is_pressed('d'):
                    y -= 1
                if keyboard.is_pressed('r'):
                    z += 1
                if keyboard.is_pressed('f'):
                    z -= 1
                if keyboard.is_pressed('t'):
                    angle += 0.3
                if keyboard.is_pressed('g'):
                    angle -= 0.3
                if keyboard.is_pressed('y'):
                    claw += 1
                if keyboard.is_pressed('h'):
                    claw -= 1
            elif mode == "hermite_test":
                if hermite_curve_run(): # if the curve is finished
                    mode = "manual"
            elif mode == "character_test":
                if character_run(): # if the character is finished
                    # final lift up the pen from paper
                    mode = "hermite_test"
                    hermite_curve_init(
                        [x, y, z],
                        [0, 0, 250],
                        [x, y, PAPER_HEIGHT + 50],
                        [0, 0, 0]
                    )
                    time.sleep(0.02)
                    continue
            elif mode == "words_test":
                if character_run(): # if the character is finished
                    character_index += 1 # go to next character
                    if character_index >= len(characters): # if finish writing all characters
                        # final lift up the pen from paper
                        mode = "hermite_test"
                        hermite_curve_init(
                            [x, y, z],
                            [0, 0, 250],
                            [x, y, PAPER_HEIGHT + 50],
                            [0, 0, 0]
                        )
                        time.sleep(0.02)
                        continue
                    
                    character = characters[character_index]
                    char_x = 250
                    char_y -= 100
                    
                    if not character_init(character, char_x, char_y):
                        mode = "manual"
                        time.sleep(0.02)
                        continue

            time.sleep(0.02)

    except Exception as e:
        print(e)
        is_emergency = True
        end_program = True

import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
from matplotlib.animation import FuncAnimation

def plot_3d():
    # Disable matplotlib hotkeys
    plt.rcParams['keymap.save'] = [] # Disable 's' hotkey
    plt.rcParams['keymap.quit'] = [] # Disable 'q' hotkey
    plt.rcParams['keymap.grid'] = [] # Disable 'g' hotkey
    plt.rcParams['keymap.yscale'] = [] # Disable 'l' hotkey
    plt.rcParams['keymap.xscale'] = [] # Disable 'k' hotkey
    plt.rcParams['keymap.fullscreen'] = [] # Disable 'f' hotkey

    fig = plt.figure()
    ax = fig.add_subplot(111, projection='3d')
    line, = ax.plot([], [], [], 'b-', label='Hermite Curve')
    point, = ax.plot([], [], [], 'ro')  # Current point

    ax.set_xlim(300, -300)
    ax.set_ylim(-300, 300)
    ax.set_zlim(-100, 500)
    ax.set_xlabel('X')
    ax.set_ylabel('Y')
    ax.set_zlabel('Z')
    ax.set_title('3D Hermite Curve')

    trajectory = []

    def update(frame):
        trajectory.append((x, y, z))
        xs, ys, zs = zip(*trajectory)
        line.set_data(xs, ys)
        line.set_3d_properties(zs)
        point.set_data([x], [y])
        point.set_3d_properties([z])
        return line, point

    ani = FuncAnimation(fig, update, frames=np.arange(0, 1, 0.01), interval=10, blit=True)
    plt.legend()
    plt.show()

# Creating a thread and passing an argument
thread = threading.Thread(target=output_json)
thread2 = threading.Thread(target=keyboard_input)
thread.start()
thread2.start()

plot_3d()

thread.join()
thread2.join()