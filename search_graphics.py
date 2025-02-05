import json
import matplotlib.pyplot as plt
import numpy as np
import matplotlib.colors as mcolors

def load_graphics_data(file_path):
    """Load the graphics data from the specified file."""
    with open(file_path, 'r', encoding='utf-8') as file:
        data = [json.loads(line) for line in file]
    return data

def find_strokes(character, graphics_data):
    """Find the strokes for the given character in the graphics data."""
    for entry in graphics_data:
        if entry['character'] == character:
            return entry['medians']
    return None

def bezier_curve(p0, p1, p2, p3, num_points=100):
    """Generate points on a cubic Bézier curve."""
    t = np.linspace(0, 1, num_points).reshape(-1, 1)  # Reshape t to (100, 1)
    p0, p1, p2, p3 = map(np.array, (p0, p1, p2, p3))  # Ensure points are numpy arrays
    # Reshape control points to (1, 2) for broadcasting
    p0 = p0.reshape(1, 2)
    p1 = p1.reshape(1, 2)
    p2 = p2.reshape(1, 2)
    p3 = p3.reshape(1, 2)
    
    # Compute the Bézier curve points
    curve = (1 - t)**3 * p0 + 3 * (1 - t)**2 * t * p1 + 3 * (1 - t) * t**2 * p2 + t**3 * p3
    return curve

def plot_strokes(strokes):
    """Plot the strokes on a 2D graph using Bézier curves."""
    hues = np.linspace(0, 0.83, len(strokes))  # HSV hue values from red (0) to purple (0.83)
    colors = [mcolors.hsv_to_rgb([hue, 1, 1]) for hue in hues]  # Convert HSV to RGB

    for stroke, color in zip(strokes, colors):
        x, y = zip(*stroke)
        plt.plot(x, y, color='black')

        # Convert stroke to numpy array for easier manipulation
        stroke = np.array(stroke)
        # Ensure we have at least four points for a Bézier curve
        if len(stroke) >= 3:
            for i in range(len(stroke) - 1):
                p0 = stroke[i]
                p3 = stroke[i + 1]
                if i - 1 >= 0:
                    magnitude = min(np.linalg.norm(stroke[i + 1] - stroke[i]), np.linalg.norm(stroke[i] - stroke[i - 1])) / np.linalg.norm(stroke[i + 1] - stroke[i - 1])
                    p1 = stroke[i] + (stroke[i + 1] - stroke[i - 1]) / 3 *magnitude  # Control point for C² continuity
                else:
                    p1 = stroke[i] + (stroke[i + 1] - stroke[i]) / 6  # Control point for C² continuity
                
                if i + 2 < len(stroke):
                    magnitude = min(np.linalg.norm(stroke[i + 2] - stroke[i+1]), np.linalg.norm(stroke[i+1] - stroke[i])) / np.linalg.norm(stroke[i + 2] - stroke[i])
                    p2 = stroke[i+1] - (stroke[i + 2] - stroke[i]) / 3 * magnitude  # Control point for C² continuity
                else:
                    p2 = stroke[i+1] - (stroke[i + 1] - stroke[i]) / 6

                curve_points = bezier_curve(p0, p1, p2, p3)
                plt.plot(curve_points[:, 0], curve_points[:, 1], color=color)
        else:
            # If fewer than 4 points, just plot them directly
            x, y = zip(*stroke)
            plt.plot(x, y, color=color)
    
    plt.xlabel('X')
    plt.ylabel('Y')
    plt.title('Character Strokes as Bézier Curves')
    plt.show()

def main():
    # Load the graphics data from graphics.txt
    graphics_data = load_graphics_data('graphics.txt')

    while True:
        # Input a Chinese character from the user
        character = input("Please input a Chinese word: ")
        
        # Find the strokes for the character
        strokes = find_strokes(character, graphics_data)
        
        if strokes:
            print(f"The strokes of the word {character} are:")
            for i, stroke in enumerate(strokes, start=1):
                print(f"Stroke {i}: {stroke}")
            plot_strokes(strokes)
        else:
            print("Word not found")

if __name__ == "__main__":
    main()