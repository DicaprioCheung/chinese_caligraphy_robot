import os
import tensorflow as tf
from tensorflow.keras.preprocessing.image import ImageDataGenerator
from tensorflow.keras.models import Sequential, load_model
from tensorflow.keras.layers import Conv2D, MaxPooling2D, Flatten, Dense, Dropout

# Check if GPU is available
gpus = tf.config.list_physical_devices('GPU')
if gpus:
    try:
        # Set memory growth to avoid allocating all GPU memory at once
        for gpu in gpus:
            tf.config.experimental.set_memory_growth(gpu, True)
        print("Using GPU:", gpus)
    except RuntimeError as e:
        print(e)
else:
    print("No GPU found, using CPU.")

# Enable eager execution
# tf.compat.v1.enable_eager_execution()

# Directories
train_dir = './train'
valid_dir = './valid'
test_dir = './test'
model_path = 'object_classification_model.h5'

# Image parameters
img_width, img_height = 150, 150
batch_size = 32

# Data generators
train_datagen = ImageDataGenerator(rescale=1./255, rotation_range=20, width_shift_range=0.2,
                                    height_shift_range=0.2, shear_range=0.2, zoom_range=0.2,
                                    horizontal_flip=True, fill_mode='nearest')

valid_datagen = ImageDataGenerator(rescale=1./255)

train_generator = train_datagen.flow_from_directory(train_dir, target_size=(img_width, img_height),
                                                    batch_size=batch_size, class_mode='categorical')

valid_generator = valid_datagen.flow_from_directory(valid_dir, target_size=(img_width, img_height),
                                                    batch_size=batch_size, class_mode='categorical')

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
        Conv2D(32, (3, 3), activation='relu', input_shape=(img_width, img_height, 3)), # 148, 148, 32
        MaxPooling2D(pool_size=(2, 2)), # 74, 74, 32
        Conv2D(64, (3, 3), activation='relu'), # 72, 72, 64
        MaxPooling2D(pool_size=(2, 2)), # 36, 36, 64
        Conv2D(128, (3, 3), activation='relu'), # 34, 34, 128
        MaxPooling2D(pool_size=(2, 2)), # 17, 17, 128
        Flatten(), # 36992
        Dense(128, activation='relu'), # 128
        Dropout(0.5), # 128
        Dense(4, activation='softmax')  # 4 classes
    ])

    # Compile the model
    model.compile(optimizer='adam', loss='categorical_crossentropy', metrics=['accuracy'])

# Train the model
model.fit(train_generator, validation_data=valid_generator, epochs=100)

# Save the model
model.save(model_path)