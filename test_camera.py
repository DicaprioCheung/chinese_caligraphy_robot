import cv2
import os
import time

# Create directory if it doesn't exist
if not os.path.exists('image'):
    os.makedirs('image')

def list_connected_cameras():
    connected_cameras = []
    for i in range(10):
        cap = cv2.VideoCapture(i)
        if cap.isOpened():
            connected_cameras.append(i)
            cap.release()
    return connected_cameras

def take_picture(camera_index):
    cap = cv2.VideoCapture(camera_index)
    if not cap.isOpened():
        print(f"Camera {camera_index} could not be opened.")
        return

    print(f"Press 'm' to take a picture from camera {camera_index} or 'q' to exit.")
    while True:
        ret, frame = cap.read()
        if not ret:
            print("Failed to grab frame.")
            break
        cv2.imshow(f'Camera {camera_index}', frame)

        key = cv2.waitKey(1)
        if key & 0xFF == ord('m'):
            # Save the picture
            timestamp = time.strftime("%Y%m%d-%H%M%S")
            filename = f'image/camera_{camera_index}_{timestamp}.png'
            cv2.imwrite(filename, frame)
            print(f"Picture saved: {filename}")
        elif key & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    cameras = list_connected_cameras()
    print("Connected USB Cameras:", cameras)

    if cameras:
        # Show feed from the first connected camera
        take_picture(cameras[0])