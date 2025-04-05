import visualkeras
from tensorflow.keras.models import load_model
model_path = 'object_classification_model.h5'
model = load_model(model_path)
from PIL import ImageFont

# Create a font object with the desired size
font = ImageFont.truetype("arial.ttf", 64)  # Adjust the size as needed
# Visualize the model architecture
visualkeras.layered_view(model, 
                         to_file='model_architecture.png', 
                         min_xy=16,  # Minimum size of the x and y dimensions for the layers
                         min_z = 16, 
                         max_z=1024, 
                         scale_z=2, 
                         scale_xy=2,
                         spacing = 50, 
                         show_dimension = True,
                         legend=True,
                         legend_text_spacing_offset = 300,
                         font=font,  # Use the custom font for layer names
                        ).show()