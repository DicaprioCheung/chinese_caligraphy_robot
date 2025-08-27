import numpy as np
import matplotlib.pyplot as plt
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



# Set up the plot with a grid of 4 rows and 4 columns
fig, axs = plt.subplots(4, 4, figsize=(16, 16))
axs = axs.flatten()  # Flatten the 2D array of axes to easily iterate over it
ax_i = 0

# Main function
def main(character, show_largest_circle=True, correction=False, color="red"):
    global ax_i, axs
    data = load_character_data('graphics.txt', character)
    if not data:
        print("Character not found.")
        return
    
    strokes = data['strokes']
    medians = data['medians']

    # Initialize a cumulative binary array
    cumulative_binary_array = np.zeros((1024, 1024), dtype=np.uint8)
    cumulative_circles = []  # To store the largest circles for each stroke, if needed for further processing
    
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
        # print(largest_circles)

        # Store the largest circles for cumulative plotting if needed
        cumulative_circles.append(largest_circles)

    ax = axs[ax_i]  # Use the last subplot for cumulative display
    ax_i += 1
    for largest_circles in cumulative_circles:
        for (x, y, radius) in largest_circles:
            if radius > 0:  # Ensure radius is valid to avoid divide by zero
                if show_largest_circle:
                    circle = plt.Circle((x, y), radius, color=color, fill=False)
                else:
                    circle = plt.Circle((x, y), 5, color=color, fill=True)
                ax.add_artist(circle)
    # Plot the cumulative binary array with dilation
    dilated_binary_array = binary_dilation(cumulative_binary_array, structure=np.ones((3, 3)))  # Dilate with a 3x3 kernel
    # reverse white and black
    dilated_binary_array = np.logical_not(dilated_binary_array) 
    ax.imshow(dilated_binary_array, cmap='gray', extent=[0, 1024, 1024, 0])

    ax.set_xlim(1024, 0)
    ax.set_ylim(0, 1024)
    ax.set_aspect('equal', adjustable='box')
    ax.tick_params(axis='both', which='both', length=0)  # Remove ticks
    ax.xaxis.set_tick_params(labelsize=0)  # Remove x-axis labels
    ax.yaxis.set_tick_params(labelsize=0)  # Remove y-axis labels
    # ax.axis('off')

# characters = "大吉大利春回大地心心相印佳人映月"
characters = "大春心佳吉回心人大大相映利地印月"
for character in characters:
    print(f"Processing character: {character}")
    main(character, show_largest_circle=True)

# plt.tight_layout(pad=0.5)  # Minimize gaps between plots
plt.subplots_adjust(hspace=0.0, wspace=0.2)  # Adjust spacing between rows and columns

# Save the cumulative plot with the title as the filename
# filename = f"plots/{title.replace(' ', '_').replace(':', '').replace('-', '_')}.png"
plt.savefig("Experiment_Control Point.png", dpi=300)  # Save the figure with high resolution
# print(f"Saved: {filename}")
# plt.show()
