import json
import keyboard
import threading
import time
import numpy as np

import serial
import serial.tools.list_ports


end_program = False
is_emergency = False

mode = "Manual Control"

x = 277.5104065
y = -13.75
z = 276.5822754
angle = 90
claw = 180

p0 = [x, y, z]
v0 = [100, 0, 0]
p1 = [250, 0, 250]
v1 = [0, 100, 0]
t = 0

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
    global x, y, z, angle, claw, is_emergency, end_program, mode, t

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
            if not no_serial_connection:
                ser.write(data.encode())
            print(data, end='', flush=True)

            # send data every 10 ms
            time.sleep(0.01)
            print('\b' * len(data), end='', flush=True)
            print(' ' * len(data), end='', flush=True)
            print('\b' * len(data), end='', flush=True)
            continue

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

        if not no_serial_connection:
            ser.write(data.encode())
            
        data = mode + " " + data
        print(data, end='', flush=True)

        # send data every 10 ms
        time.sleep(0.01)
        print('\b' * len(data), end='', flush=True)
        print(' ' * len(data), end='', flush=True)
        print('\b' * len(data), end='', flush=True)

def keyboard_input():
    global x, y, z, angle, claw, is_emergency, end_program, mode, t, p0, v0, p1, v1
    while True:
        if keyboard.is_pressed(' '):
            is_emergency = True
        if keyboard.is_pressed('\b'):
            is_emergency = False

        if keyboard.is_pressed('esc'):
            end_program = True
            break

        if keyboard.is_pressed('1'):
            mode = "Manual Control"
        if keyboard.is_pressed('2'):
            if mode != "Hermite Curve back to start":
                t = 0
                p0 = [x, y, z]
            mode = "Hermite Curve back to start"
        
        if mode == "Manual Control":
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
                angle += 0.1
            if keyboard.is_pressed('g'):
                angle -= 0.1
            if keyboard.is_pressed('y'):
                claw += 0.1
            if keyboard.is_pressed('h'):
                claw -= 0.1
        elif mode == "Hermite Curve back to start":
            temp = hermite_curve(p0, v0, p1, v1, t)
            x = temp[0][0]
            y = temp[0][1]
            z = temp[0][2]
            if t < 1:
                t = t + 0.005
            else:
                t = 1

        time.sleep(0.01)

import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
from matplotlib.animation import FuncAnimation


def plot_3d():
    # Disable matplotlib hotkeys
    plt.rcParams['keymap.save'] = []
    plt.rcParams['keymap.quit'] = []
    plt.rcParams['keymap.grid'] = []
    plt.rcParams['keymap.yscale'] = []
    plt.rcParams['keymap.xscale'] = []
    plt.rcParams['keymap.fullscreen'] = []

    fig = plt.figure()
    ax = fig.add_subplot(111, projection='3d')
    line, = ax.plot([], [], [], 'b-', label='Trajectory')
    point, = ax.plot([], [], [], 'ro')  # Current point

    ax.set_xlim(200, 300)
    ax.set_ylim(-50, 50)
    ax.set_zlim(200, 300)
    ax.set_xlabel('X')
    ax.set_ylabel('Y')
    ax.set_zlabel('Z')
    ax.set_title('Robotic Arm Trajectory')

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
# thread3 = threading.Thread(target=plot_3d)
thread.start()
thread2.start()
# thread3.start()

plot_3d()

thread.join()
thread2.join()
# thread3.join()