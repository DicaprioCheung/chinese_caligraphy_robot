import json
import keyboard
import threading
import time

import serial
import serial.tools.list_ports


x = 277.5104065
y = -13.75
z = 276.5822754
angle = 90
claw = 180

end_program = False
is_emergency = False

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
            if not no_serial_connection:
                ser.write(data.encode())
            print(data)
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
        print(data)

        # send data every 10 ms
        time.sleep(0.01)

def keyboard_input():
    global x, y, z, angle, claw, is_emergency, end_program
    while True:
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

        if keyboard.is_pressed(' '):
            is_emergency = True
        if keyboard.is_pressed('\n'):
            is_emergency = False

        if keyboard.is_pressed('esc'):
            end_program = True
            break

        time.sleep(0.01)


# Creating a thread and passing an argument
thread = threading.Thread(target=output_json)
thread2 = threading.Thread(target=keyboard_input)
thread.start()
thread2.start()
thread.join()
thread2.join()