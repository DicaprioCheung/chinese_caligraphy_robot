import threading
import time
import keyboard

x = 1
y = 2
z = 3

end_program = False

def print_coord():
    global x, y, z, end_program
    while True:
        if end_program:
            break
        print(f"x: {x}, y: {y}, z: {z}")
        time.sleep(0.5)

def update_coord():
    global x, y, z, end_program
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

        if keyboard.is_pressed(' '):
            x = 0
            y = 0
            z = 0
        if keyboard.is_pressed('\n'):
            x = 1
            y = 2
            z = 3


        if keyboard.is_pressed('esc'):
            end_program = True
            break

        time.sleep(0.01)


# Creating a thread and passing an argument
thread = threading.Thread(target=print_coord)
thread2 = threading.Thread(target=update_coord)
thread.start()
thread2.start()
thread.join()
thread2.join()