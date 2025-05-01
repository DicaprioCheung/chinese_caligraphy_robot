import numpy as np
import matplotlib.pyplot as plt
import imageio
import svgpathtools
from scipy.ndimage import distance_transform_edt
from scipy.ndimage import binary_dilation

# Load character data from graphics.txt
def load_character_data(filename, character):
    with open(filename, 'r', encoding='utf-8') as file:
        for line in file:
            data = eval(line.strip())
            if data['character'] == character:
                return data
    return None

# Create a binary array from SVG path
def create_binary_array(stroke):
    binary_array = np.zeros((1024, 1024), dtype=np.uint8)
    
    path = svgpathtools.parse_path(stroke)
    for segment in path:
        # Sample points along the segment
        for t in np.linspace(0, 1, num=1000):
            point = segment.point(t)
            x = (1024 - np.clip(point.real, 0, 1024)).astype(int)
            y = (np.clip(point.imag, -124, 900) + 124).astype(int)
            binary_array[y, x] = 1

    return binary_array

# Find the largest circle that fits inside the binary array at given points
def largest_fitting_circle(binary_array, points):
    # Compute the distance transform of the binary array
    distance_transform = distance_transform_edt(binary_array == 0)  # Distance to the nearest edge

    largest_circles = []
    
    for point in points:
        # Get the distance at the specified point
        y, x = point[1], point[0]  # Note the order of coordinates
        if 0 <= y < distance_transform.shape[0] and 0 <= x < distance_transform.shape[1]:
            radius = distance_transform[y, x]  # Maximum radius that fits
            largest_circles.append((point, radius))  # Store the point and radius as an integer
    
    return largest_circles

def create_frames(largest_circles, cumulative_binary_array, num_frames=300):
    frames = []
    dilated_array = binary_dilation(cumulative_binary_array, structure=np.ones((3, 3)))  # Dilate once for use in frames
    total_circles = len(largest_circles)
    for frame_idx in range(total_circles * 5):
        plt.figure(figsize=(10, 10))
        
        # Plot the dilated binary array
        plt.imshow(np.logical_not(dilated_array), cmap='gray', extent=[0, 1024, 1024, 0], alpha=0.5)

        for i, (point, max_radius) in enumerate(largest_circles):
            if frame_idx < i * 5:
                radius = 1
            elif frame_idx >= (i + 1) * 5:
                radius = max_radius
            else:
                radius = ((frame_idx - i * 5 + 1) / 5) * max_radius  # Gradually increase radius
            if radius > 0:
                circle = plt.Circle((point[0], point[1]), radius, color='red', fill=False)
                plt.gca().add_artist(circle)
        
        plt.xlim(1024, 0)
        plt.ylim(0, 1024)
        plt.gca().set_aspect('equal', adjustable='box')
        plt.axis('off')
        
        # Save the current frame
        filename = f'largest_circles_animation/frame_{frame_idx}.png'
        plt.savefig(filename, dpi=300)
        frames.append(imageio.imread(filename))
        plt.close()
    
    return frames

def save_gif(frames, filename='animation.gif'):
    imageio.mimsave(filename, frames, duration=0.1)

# Example usage with character data
character = '大'
# character = '利'
data = load_character_data('graphics.txt', character)
strokes = data['strokes']
medians = data['medians']

# Initialize cumulative binary array
cumulative_binary_array = np.zeros((1024, 1024), dtype=np.uint8)

largest_circles = []
for i, stroke in enumerate(strokes):
    binary_array = create_binary_array(stroke)
    cumulative_binary_array = np.logical_or(cumulative_binary_array, binary_array)  # Update cumulative array
    median_points = medians[i]
    median_points = [(1024 - point[0], point[1] + 124) for point in median_points]
    largest_circles += largest_fitting_circle(binary_array, median_points)

# Generate frames and save as GIF
frames = create_frames(largest_circles, cumulative_binary_array)
save_gif(frames, filename='largest_circles_animation.gif')