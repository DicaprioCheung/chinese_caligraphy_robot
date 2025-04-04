import numpy as np
import matplotlib.pyplot as plt
import svgpathtools
from scipy.ndimage import distance_transform_edt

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
        for t in np.linspace(0, 1, num=100):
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

# Main function
def main(character):
    data = load_character_data('graphics.txt', character)
    if not data:
        print("Character not found.")
        return
    
    strokes = data['strokes']
    medians = data['medians']

    # Initialize a cumulative binary array
    cumulative_binary_array = np.zeros((1024, 1024), dtype=np.uint8)
    
    # Set up the plot
    plt.figure(figsize=(10, 10))
    
    for i, stroke in enumerate(strokes):
        binary_array = create_binary_array(stroke)

        # Add the binary array to the cumulative binary array
        cumulative_binary_array = np.logical_or(cumulative_binary_array, binary_array)
        
        # Get the median points for the current stroke
        median_points = medians[i]
        median_points = [(1024 - point[0], point[1] + 124) for point in median_points]  # Invert y-axis for proper orientation
        # print(median_points)
        
        # Find the largest fitting circles for the median points
        largest_circles = largest_fitting_circle(binary_array, median_points)
        print(largest_circles)

        # Plot the binary array
        # plt.imshow(binary_array, cmap='gray', extent=[0, 1024, 1024, 0])
        
        # Draw circles for the largest fitting circles
        for (point, radius) in largest_circles:
            if radius > 0:  # Ensure radius is valid to avoid divide by zero
                circle = plt.Circle((point[0], point[1]), radius, color='red', fill=False)
                plt.gca().add_artist(circle)
    
    # Plot the cumulative binary array
    plt.imshow(cumulative_binary_array, cmap='gray', extent=[0, 1024, 1024, 0])
    
    plt.xlim(1024, 0) # Invert x-axis for proper orientation
    plt.ylim(0, 1024)  
    plt.gca().set_aspect('equal', adjustable='box')
    plt.title(f'Largest Fitting Circles for {character}')
    plt.show()

# Example usage
# main('⺀')  # Replace with the desired character
# main('利')
# main('大')
main('我')
# main('鎏')