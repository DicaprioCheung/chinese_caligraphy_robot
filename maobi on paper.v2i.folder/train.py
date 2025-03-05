import os
import tensorflow as tf
from tensorflow.keras.preprocessing.image import ImageDataGenerator
from tensorflow.keras.models import Sequential, load_model
from tensorflow.keras.layers import Conv2D, MaxPooling2D, Flatten, Dense, Dropout
from tensorflow.keras.callbacks import ModelCheckpoint

# Directories
train_dir = './train'
valid_dir = './valid'
test_dir = './test'
model_path = 'object_classification_model.h5'
checkpoint_path = 'best_model.h5'

# Image parameters
img_width, img_height = 480, 480
batch_size = 32

# Data generators
train_datagen = ImageDataGenerator(
    rescale=1./255,
    rotation_range=15,
    width_shift_range=0.2,
    height_shift_range=0.2,
    shear_range=0.2,
    zoom_range=0.2,
    horizontal_flip=True,
    brightness_range=[0.75, 1.25],
    channel_shift_range=0.15,
    fill_mode='nearest'
)

valid_datagen = ImageDataGenerator(rescale=1./255)

train_generator = train_datagen.flow_from_directory(
    train_dir,
    target_size=(img_width, img_height),
    batch_size=batch_size,
    color_mode='grayscale',
    class_mode='categorical'
)

valid_generator = valid_datagen.flow_from_directory(
    valid_dir,
    target_size=(img_width, img_height),
    batch_size=batch_size,
    color_mode='grayscale',
    class_mode='categorical'
)

# Check if a saved model exists
if os.path.exists(model_path):
    print(f"Loading model from {model_path}")
    model = load_model(model_path)
    # Recompile the model to ensure metrics are set up correctly
    model.compile(optimizer='adam', loss='categorical_crossentropy', metrics=['accuracy'])
else:
    print("Creating a new model")
    # Model definition
    model = Sequential([
        Conv2D(32, (3, 3), activation='relu', input_shape=(img_width, img_height, 1)), # 478, 478, 32
        MaxPooling2D(pool_size=(2, 2)), # 239, 239, 32
        Conv2D(64, (3, 3), activation='relu'), # 237, 237, 64
        MaxPooling2D(pool_size=(2, 2)), # 118, 118, 64
        Conv2D(128, (3, 3), activation='relu'), # 116, 116, 128
        MaxPooling2D(pool_size=(2, 2)), # 58, 58, 128
        Flatten(), # 43008
        Dense(128, activation='relu'), # 128
        Dropout(0.5), # 128
        Dense(3, activation='softmax')  # 3 classes
    ])

    # Compile the model
    model.compile(optimizer='adam', loss='categorical_crossentropy', metrics=['accuracy'])

# Define the ModelCheckpoint callback
checkpoint = ModelCheckpoint(
    checkpoint_path,
    monitor='val_accuracy',
    save_best_only=True,
    save_weights_only=False,
    mode='max',
    verbose=1
)

# Train the model with the checkpoint callback
model.fit(train_generator, validation_data=valid_generator, epochs=100, callbacks=[checkpoint])

# Save the final model
model.save(model_path)