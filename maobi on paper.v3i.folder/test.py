import cv2
import numpy as np
import tensorflow as tf
import os
import time

# Create directory if it doesn't exist
if not os.path.exists('../image'):
    os.makedirs('../image')

# Load the trained model
model = tf.keras.models.load_model('object_classification_model.h5')
# model = tf.keras.models.load_model('best_model.h5')

# Class labels
class_labels = ['maobi_off_paper', 'maobi_on_paper', 'no_maobi']

# Start capturing from the USB camera
cap = cv2.VideoCapture(0)

if not cap.isOpened():
    print("Error: Could not open USB camera.")
    exit()

while True:
    ret, frame = cap.read()
    if not ret:
        print("Error: Could not read frame.")
        break

    # Preprocess the image
    img = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)  # Convert to grayscale
    img = cv2.resize(img, (320, 240))  # Resize to match model input shape
    img = cv2.equalizeHist(img)  # Apply auto-contrast via histogram equalization
    img = img / 255.0  # Rescale pixel values
    img = np.expand_dims(img, axis=-1)  # Add channel dimension for grayscale
    img = np.expand_dims(img, axis=0)  # Add batch dimension

    # Predict the class
    predictions = model.predict(img)
    class_index = np.argmax(predictions[0])
    class_label = class_labels[class_index]

    key = cv2.waitKey(1)
    if key & 0xFF == ord('m'):
        # Save the picture
        timestamp = time.strftime("%Y%m%d-%H%M%S")
        filename = f'../image/camera_0_{timestamp}.png'
        cv2.imwrite(filename, frame)
        print(f"Picture saved: {filename}")
    elif key & 0xFF == ord('q'):
        break

    # Display the label on the frame
    cv2.putText(frame, f'Class: {class_label}', (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
    cv2.imshow('Camera', frame)

# Release the camera and close windows
cap.release()
cv2.destroyAllWindows()