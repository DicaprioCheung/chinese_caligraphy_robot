import serial.tools.list_ports

ports = serial.tools.list_ports.comports()
for port in ports:
    print(port.device)

print("Please enter the port you would like to use:")
port = input()
print(f"Port selected: {port}")
