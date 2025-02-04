import json
import serial
import tkinter as tk
from tkinter import ttk, messagebox

import serial.tools.list_ports

ports = serial.tools.list_ports.comports()
for port in ports:
    print(port.device)

# Configure the serial connection
ser = serial.Serial("COM4", 115200)  # Change "COM3" to your actual port

class MinimalApp:

    def __init__(self):
        # Initialize the GUI
        self.init_gui()

    def init_gui(self):
        self.root = tk.Tk()
        self.root.title("Control Command Input")
        
        # Command Type Dropdown
        self.cmd_type_label = tk.Label(self.root, text="Command Type:")
        self.cmd_type_label.pack()
        
        self.cmd_type_var = tk.StringVar()
        self.cmd_type_dropdown = ttk.Combobox(self.root, textvariable=self.cmd_type_var)
        self.cmd_type_dropdown['values'] = [
            "EMERGENCY_STOP (0)", 
            "ANGLE_CTRL (1)", 
            "ANGLE_CTRL_INIT (11)", 
            "COORD_CTRL (2)", 
            "COORD_CTRL_INIT (12)", 
            "ST_POS_CTRL (3)", 
            "ST_POS_CTRL_INIT (13)"
        ]
        self.cmd_type_dropdown.pack()

        # Create input fields for parameters
        self.param_frame = tk.Frame(self.root)
        self.param_frame.pack()

        self.params = {}
        for i in range(1, 6):
            label = tk.Label(self.param_frame, text=f"P{i}:")
            label.grid(row=i-1, column=0)
            entry = tk.Entry(self.param_frame)
            entry.grid(row=i-1, column=1)
            self.params[f"P{i}"] = entry

        self.speed_entries = {}
        for i in range(1, 6):
            label = tk.Label(self.param_frame, text=f"S{i}:")
            label.grid(row=i+4, column=0)
            entry = tk.Entry(self.param_frame)
            entry.grid(row=i+4, column=1)
            self.speed_entries[f"S{i}"] = entry

        self.acc_entries = {}
        for i in range(1, 6):
            label = tk.Label(self.param_frame, text=f"A{i}:")
            label.grid(row=i+9, column=0)
            entry = tk.Entry(self.param_frame)
            entry.grid(row=i+9, column=1)
            self.acc_entries[f"A{i}"] = entry

        # Submit Button
        self.submit_button = tk.Button(self.root, text="Submit", command=self.submit_command)
        self.submit_button.pack()

        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        self.root.mainloop()

    def on_closing(self):
        self.root.destroy()
        ser.close()  # Close the serial connection

    def submit_command(self):
        cmd_type = self.cmd_type_var.get().split()[1].strip("()")  # Get the command type number
        
        try:
            params = {key: int(entry.get()) for key, entry in self.params.items() if entry.get()}
            speeds = {key: int(entry.get()) for key, entry in self.speed_entries.items() if entry.get()}
            accs = {key: int(entry.get()) for key, entry in self.acc_entries.items() if entry.get()}

            if cmd_type == "1":  # ANGLE_CTRL
                data = json.dumps({
                    "T": 1,
                    **params,
                    **speeds,
                    **accs
                })
            elif cmd_type == "2":  # COORD_CTRL
                data = json.dumps({
                    "T": 2,
                    **params,
                })
            elif cmd_type == "3":  # ST_POS_CTRL
                data = json.dumps({
                    "T": 3,
                    **params,
                    **speeds,
                    **accs
                })
            elif cmd_type == "0":  # EMERGENCY_STOP
                data = json.dumps({"T": 0})
            elif cmd_type == "11":  # ANGLE_CTRL_INIT
                data = json.dumps({"T": 11})
            elif cmd_type == "12":  # COORD_CTRL_INIT
                data = json.dumps({"T": 12})
            elif cmd_type == "13":  # ST_POS_CTRL_INIT
                data = json.dumps({"T": 13})
            else:
                messagebox.showerror("Error", "Invalid command type selected.")
                return

            ser.write(data.encode())
            print(data)
            messagebox.showinfo("Success", "Command sent successfully.")
        except ValueError as e:
            messagebox.showerror("Input Error", "Please enter valid integers in the fields.")

if __name__ == '__main__':
    MinimalApp()