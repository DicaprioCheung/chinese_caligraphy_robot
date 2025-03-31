import numpy as np
import matplotlib.pyplot as plt
import svgpathtools
from scipy.ndimage import binary_fill_holes
from skimage.draw import disk

# Load character data from graphics.txt
def load_character_data(filename, character):
    with open(filename, 'r', encoding='utf-8') as file:
        for line in file:
            data = eval(line.strip())
            if data['character'] == character:
                return data
    return None

# Create a binary array from SVG paths
def create_binary_array(strokes):
    binary_array = np.zeros((1024, 1024), dtype=np.uint8)

    for stroke in strokes:
        path = svgpathtools.parse_path(stroke)
        for segment in path:
            # Sample points along the segment
            for t in np.linspace(0, 1, num=100):
                point = segment.point(t)
                x = np.clip(point.real, 0, 1023).astype(int)
                y = (900 - np.clip(point.imag, -124, 900)).astype(int)
                binary_array[y, x] = 1

    # Fill holes in the binary array
    binary_array_filled = binary_fill_holes(binary_array)
    return binary_array_filled

# Find the largest circle that fits inside the binary array at given points
def largest_fitting_circle(binary_array, points):
    largest_circles = []
    
    for point in points:
        r = 0
        while True:
            rr, cc = disk((point[1], point[0]), r)
            if np.all(rr < binary_array.shape[0]) and np.all(cc < binary_array.shape[1]):
                if np.any(binary_array[rr, cc] == 0):
                    break
            r += 1
        largest_circles.append((point, r - 1))  # r-1 is the radius of the largest fitting circle
    
    return largest_circles

# Main function
def main(character):
    data = load_character_data('graphics.txt', character)
    if not data:
        print("Character not found.")
        return
    
    strokes = data['strokes']
    medians = data['medians']
    
    binary_array = create_binary_array(strokes)
    
    # Flatten the lists of medians
    median_points = [point for median in medians for point in median]
    
    largest_circles = largest_fitting_circle(binary_array, median_points)

    # Plotting the results
    plt.imshow(binary_array, cmap='gray')
    for (point, radius) in largest_circles:
        circle = plt.Circle((point[0], 900 - point[1]), radius, color='red', fill=False)
        plt.gca().add_artist(circle)
    
    plt.xlim(0, 1024)
    plt.ylim(0, 1024)
    plt.gca().set_aspect('equal', adjustable='box')
    plt.title(f'Largest Fitting Circles for {character}')
    plt.show()

# Example usage
# main('⺀')  # Replace with the desired character
main('利')