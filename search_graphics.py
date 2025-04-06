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

def hermite_curve(p0, v0, p1, v1, t):
    """Generate points on a Hermite curve."""
    t = np.array(t).reshape(-1, 1)  # Ensure t is a numpy array and reshape to (n, 1)
    h00 = 2 * t**3 - 3 * t**2 + 1
    h10 = t**3 - 2 * t**2 + t
    h01 = -2 * t**3 + 3 * t**2
    h11 = t**3 - t**2

    p0, p1, v0, v1 = map(np.array, (p0, p1, v0, v1))  # Ensure points and tangents are numpy arrays
    p0 = p0.reshape(1, 2)
    p1 = p1.reshape(1, 2)
    v0 = v0.reshape(1, 2)
    v1 = v1.reshape(1, 2)

    curve = h00 * p0 + h10 * v0 + h01 * p1 + h11 * v1
    return curve

def move_straight(p0, p1, t):
    t = np.array(t).reshape(-1, 1)  # Ensure t is a numpy array and reshape to (n, 1)
    return np.array(p0) + (np.array(p1) - np.array(p0)) * t

def plot_strokes(strokes):
    """Plot the strokes on a 2D graph using Hermite curves."""
    hues = np.linspace(0, 0.83, len(strokes))  # HSV hue values from red (0) to purple (0.83)
    colors = [mcolors.hsv_to_rgb([hue, 1, 1]) for hue in hues]  # Convert HSV to RGB

    for stroke, color in zip(strokes, colors):
        # Convert stroke to numpy array for easier manipulation
        stroke = np.array(stroke)

        # Scatter the original stroke points
        plt.scatter(stroke[:, 0], stroke[:, 1], color=color, label='Stroke Points', s=10)

        # Ensure we have at least two points for a Hermite curve
        if len(stroke) >= 2:
            for i in range(len(stroke) - 1):
                p0 = stroke[i]
                p1 = stroke[i + 1]

                K = 1

                # Calculate tangents (v0 and v1)
                if i - 1 >= 0:
                    magnitude = min(np.linalg.norm(stroke[i + 1] - stroke[i]), np.linalg.norm(stroke[i] - stroke[i - 1])) / np.linalg.norm(stroke[i + 1] - stroke[i - 1])
                    v0 = (stroke[i + 1] - stroke[i - 1]) * K * magnitude # Average of previous and next segment
                else:
                    v0 = (stroke[i + 1] - stroke[i]) * K  # Forward difference for the first point

                if i + 2 < len(stroke):
                    magnitude = min(np.linalg.norm(stroke[i + 2] - stroke[i+1]), np.linalg.norm(stroke[i+1] - stroke[i])) / np.linalg.norm(stroke[i + 2] - stroke[i])
                    v1 = (stroke[i + 2] - stroke[i]) * K * magnitude  # Average of previous and next segment
                else:
                    v1 = (stroke[i + 1] - stroke[i]) * K  # Backward difference for the last point

                # Generate Hermite curve points
                t = np.linspace(0, 1, 100)
                # curve_points = hermite_curve(p0, v0, p1, v1, t)
                curve_points = move_straight(p0, p1, t)
                plt.plot(curve_points[:, 0], curve_points[:, 1], color=color)
        else:
            # If fewer than 2 points, just plot them directly
            x, y = zip(*stroke)
            plt.plot(x, y, color=color)

    plt.xlabel('X')
    plt.ylabel('Y')
    # plt.title(f'Character Strokes as Hermite Splines at k = {K}')
    plt.title(f'Character Strokes as Straight Lines')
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