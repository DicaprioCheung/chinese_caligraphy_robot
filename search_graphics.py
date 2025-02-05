import json
import matplotlib.pyplot as plt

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

def plot_strokes(strokes):
    """Plot the strokes on a 2D graph."""
    for stroke in strokes:
        x, y = zip(*stroke)
        plt.plot(x, y)
    plt.xlabel('X')
    plt.ylabel('Y')
    plt.title('Character Strokes')
    # plt.gca().invert_yaxis()  # Invert Y axis to match typical graphics coordinates
    plt.show()

def main():
    # Load the graphics data from graphics.txt
    graphics_data = load_graphics_data('graphics.txt')

    while True:
        # Input a Chinese character from the user
        character = input("Please input a chinese word: ")
        
        # Find the strokes for the character
        strokes = find_strokes(character, graphics_data)
        
        if strokes:
            print(f"The strokes of the word {character} is:")
            for i, stroke in enumerate(strokes, start=1):
                print(f"Stroke {i}: {stroke}")
            plot_strokes(strokes)
        else:
            print("Word not found")

if __name__ == "__main__":
    main()