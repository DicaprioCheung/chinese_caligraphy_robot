import json
import matplotlib.pyplot as plt

from svgpathtools import parse_path

def load_graphics_data(filename):
    with open(filename, 'r', encoding='utf-8') as file:
        data = file.readlines()
    return [json.loads(line) for line in data]

def plot_character(character_data):
    plt.figure(figsize=(8, 8))
    
    # Plot strokes
    for stroke in character_data['strokes']:
        path = parse_path(stroke)
        x, y = [], []
        for segment in path:
            for point in [segment.start, segment.end]:
                x.append(point.real)
                y.append(point.imag)
        plt.plot(x, y, color='black')

    # Plot medians
    for median in character_data['medians']:
        x, y = zip(*median)
        plt.scatter(x, y, color='red', s=50)

    plt.title(f"汉字: {character_data['character']}")
    plt.gca().set_aspect('equal', adjustable='box')
    plt.axis('off')
    plt.show()

def main():
    filename = 'graphics.txt'
    graphics_data = load_graphics_data(filename)
    
    character = input("请输入一个汉字: ")
    character_data = next((item for item in graphics_data if item['character'] == character), None)
    
    if character_data:
        plot_character(character_data)
    else:
        print("未找到该汉字的笔画数据。")

if __name__ == "__main__":
    main()