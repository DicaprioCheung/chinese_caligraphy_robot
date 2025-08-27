import numpy as np
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D, art3d

import matplotlib.colors as mcolors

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
        for t in np.linspace(0, 1, num=1000):
            point = segment.point(t)
            x = (1024 - np.clip(point.real, 0, 1024)).astype(int)
            y = (np.clip(point.imag, -124, 900) + 124).astype(int)
            binary_array[y, x] = 1

    return binary_array

# Function to find the largest fitting circle
def largest_fitting_circle(binary_array, points, correction=False):
    distance_transform = distance_transform_edt(binary_array == 0)
    largest_circles = []
    
    for point in points:
        y, x = point[1], point[0]
        if 0 <= y < distance_transform.shape[0] and 0 <= x < distance_transform.shape[1]:
            radius = distance_transform[y, x]
            largest_circles.append([point[0], point[1], radius])
    
    if correction:
        for i in range(len(largest_circles)-1, 0, -1):
            direction = np.array(largest_circles[i][0:2]) - np.array(largest_circles[i-1][0:2])
            direction = direction / np.linalg.norm(direction)
            if largest_circles[i][2] > 20:
                largest_circles[i][0] += direction[0] * (largest_circles[i][2] - 20 + 30)
                largest_circles[i][1] += direction[1] * (largest_circles[i][2] - 20 + 30)
            else:
                largest_circles[i][0] += direction[0] * 10
                largest_circles[i][1] += direction[1] * 10
    return largest_circles

# Main function
def main(character, show_largest_circle=True, correction=False):
    data = load_character_data('graphics.txt', character)
    if not data:
        print("Character not found.")
        return
    
    strokes = data['strokes']
    medians = data['medians']

    # Initialize a cumulative binary array
    cumulative_binary_array = np.zeros((1024, 1024), dtype=np.uint8)
       
    hues = np.linspace(0, 0.83, len(strokes))  # HSV hue values from red (0) to purple (0.83)
    colors = [mcolors.hsv_to_rgb([hue, 1, 1]) for hue in hues]  # Convert HSV to RGB

    # Create a 3D plot
    fig = plt.figure(figsize=(10, 10))
    ax = fig.add_subplot(111, projection='3d')

    for i, stroke in enumerate(strokes):
        binary_array = create_binary_array(stroke)

        # Add the binary array to the cumulative binary array
        cumulative_binary_array = np.logical_or(cumulative_binary_array, binary_array)
        
        # Get the median points for the current stroke
        median_points = medians[i]
        median_points = [(1024 - point[0], point[1] + 124) for point in median_points]  # Invert y-axis for proper orientation
        # print(median_points)
        
        # Find the largest fitting circles for the median points
        largest_circles = largest_fitting_circle(binary_array, median_points, correction)
        print(largest_circles)

        color = colors[i]  # Assign a unique color for each stroke
        for (x, y, radius) in largest_circles:
            if radius > 0:  # Ensure radius is valid to avoid divide by zero
                if show_largest_circle:
                    circle = plt.Circle((x, y), radius, color=color, fill=False)
                    ax.add_patch(circle)
                    art3d.pathpatch_2d_to_3d(circle, z=0, zdir="z")
                else:
                    ax.scatter(x, y, 0, color=color, s=10)

                # Add a line from (center_x, center_y, 0) to (center_x, center_y, radius)
                ax.plot([x, x], [y, y], [0, 30 + (20 - float(radius)) / 4], color=color)
                ax.scatter(x, y, 30 + (20 - float(radius)) / 4, color=color, s=10)

    for x in range(1024):
        for y in range(1024):
            if cumulative_binary_array[y, x]:
                ax.scatter(x, y, 0, color='black', s=0.5)

    ax.set_xlim(1024, 0)
    ax.set_ylim(0, 1024)
    ax.set_zlim(0, 50)
    ax.set_xlabel("X")
    ax.set_ylabel("Y")
    ax.set_zlabel("Z")
    ax.set_title(f"3D Plot")

    ax.view_init(elev=30, azim=-60)  # Adjust view angle for better visualization

    plt.savefig(f"3d_plot.png", dpi=300)
    plt.show()

# Example usage
# main('利', show_largest_circle=False)
main('利', show_largest_circle=True)