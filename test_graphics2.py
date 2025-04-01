import numpy as np
import matplotlib.pyplot as plt
import svgpathtools
from scipy.ndimage import distance_transform_edt

# Load character data from graphics.txt
def load_character_data(filename):
    characters = []
    with open(filename, 'r', encoding='utf-8') as file:
        for line in file:
            data = eval(line.strip())
            characters.append(data)
    return characters

# Find the largest circle that fits inside the binary array at given points
def largest_fitting_circle(stroke, points):
    binary_array = np.zeros((1024, 1024), dtype=np.uint8)
    
    path = svgpathtools.parse_path(stroke)
    for segment in path:
        # Sample points along the segment
        for t in np.linspace(0, 1, num=100):
            point = segment.point(t)
            x = (1024 - np.clip(point.real, 0, 1024)).astype(int)
            y = (np.clip(point.imag, -124, 900) + 124).astype(int)
            binary_array[y, x] = 1

    # Compute the distance transform of the binary array
    distance_transform = distance_transform_edt(binary_array == 0)  # Distance to the nearest edge

    largest_circles = []
    
    for point in points:
        # Get the distance at the specified point
        y, x = point[1], point[0]  # Note the order of coordinates
        if 0 <= y < distance_transform.shape[0] and 0 <= x < distance_transform.shape[1]:
            radius = distance_transform[y, x]  # Maximum radius that fits
            largest_circles.append(radius)  # Store only the radius
    
    return largest_circles

# Main function
def main():
    characters_data = load_character_data('graphics.txt')
    # all_radii = [
    #     radius
    #     for data in characters_data
    #     for stroke, median_points in zip(data['strokes'], data['medians'])
    #     for radius in largest_fitting_circle(stroke, [(1024 - point[0], point[1] + 124) for point in median_points])
    # ]

    all_radii = []

    for data in characters_data:
        for stroke, median_points in zip(data['strokes'], data['medians']):
            all_radii.extend(largest_fitting_circle(stroke, [(1024 - point[0], point[1] + 124) for point in median_points]))
        print(data['character'] + ':' + str(len(data['strokes'])) + ' ' + str(np.average(all_radii))+ ' ' + str(np.min(all_radii))+ ' ' + str(np.max(all_radii)))

        
    
    # Plot the distribution of radii
    plt.figure(figsize=(10, 6))
    plt.hist(all_radii, bins=30, color='blue', alpha=0.7)
    plt.title('Distribution of Largest Fitting Circle Radii')
    plt.xlabel('Radius')
    plt.ylabel('Frequency')
    plt.grid(axis='y', alpha=0.75)
    plt.show()

# Execute the main function
main()