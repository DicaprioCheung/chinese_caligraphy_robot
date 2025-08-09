# Chinese Calligraphy Robotic Arm

This project aims to use a 5 DoF Robotic Arm to write Chinese Calligraphy with the following features:
- 3D Hermite Curve-based Path Planning Algorithm 
  - to draw smooth curved lines,
  - to control the thickness of the strokes,
  - to lift up the brush smotthly and naturally
- YOLOv8 Object Classification Model using a simple web camera
  - to detect whether the brush is touching the paper by detecting whether the brush is bent or not
  - to calibrate the position where the robotic arm holds the brush
- ChatGPT-suggested Chinese characters input
  - HKUST ChatGPT API supported (probably not working now as I graduated)
  - by using a system prompt, we limit the output of ChatGPT to be 4 Chinese Characters

This project is used for the following:
- HKUST ECE FYP 2024-25 WKT06a-24 Computer Vision-based Path Planning for Robot Manipulator Using Bézier Curves
- ISAM Makerspace 2025 UC Berkeley Poster #165 3D Hermite Curve-based Path Planning on Robot Manipulator for Chinese Calligraphy - Best Student Poster
- IET YPEC 2025 Empowering Robotic Calligraphy Through AI-Driven 3D Path Planning
- IEEE TENCON 2025 Advanced 3D Path Planning for Robotic Calligraphy Based on LLM-Driven Text Prompts (Not yet reviewed)

## Project Structure Overview

- `main.py` - the single code file that does everything
- `graphics.txt` - the Chinese Characters dataset, downloaded from https://github.com/skishore/makemeahanzi
- `best_model.h5` - my best trained YOLOv8 model used by `main.py`
- `maobi on paper.vXi.folder/*` - my YOLOv8 dataset annotated in Roboflow and trained and tested
- all other .py - they are either testing codes, or codes to generate the nice graphs/images you see
- `image/*` - images taken with my web camera, used to create YOLO dataset
- `recordings/*` - recordings recorded with my web camera, used for presentations
- `command.txt` - the provided JSON commands to control the robotic arm
- all other folders - they are temporary folders to generate GIFs for presentations

## Code details
### main.py

most of the code is in main.py. other python code are for simple testing and graphs generating for presentations.

main.py has 5 threads:
- main thread: UI control (tkinter UI must be main thread)
- main_control_thread: bezier curve control logic
- output_json: send JSON signal to control robotic arm
- keyboard_input: accepts keyboard input
- update_camera_feed: handle web cam, CV, ML

#### main_control_thread
main_control_thread runs in a non-blocking finite state machine(fsm) format. 
- `mode`: the state of the fsm
- `mode_init_do_once`: to handle variable initialization when we first enters a new state in fsm

The main_control_thread directly output variables x, y, z, angle, claw, is_emergency to output_json thread to control the robotic arm.

#### mode
- "Manual Control": manual control mode
- "Hermite Curve back to start"/'Hermite': run a single Hermite curve
- "3D Spline write Character"/'Character 3D': run 3D Hermite spline (with largest fitting circle) to write 1 single character
- "word_3d_test"/'Fai Chun 3D': run 3D Hermite spline (with largest fitting circle) to write 4 characters

The modes below are only for comparison and not that useful:
- "2D Spline write Character"/'Character': run 2D Hermite spline (with fixed z coordinate) to write 1 single character
- "word_test"/'Fai Chun': run 2D Hermite spline (with fixed z coordinate) to write 4 characters

- "Straight Line back to start"/'straight'(todo): run 3D Straight line to replace hermite_test
- "Straight Line write Character"/'Character Straight'(todo): run 2D Straight line (with fixed z coordinate) to write 1 single character
- "Straight Line write Fai Chun"/'Fai Chun Straight'(todo): run 2D Straight line (with fixed z coordinate) to write 4 characters

### 我 with the red circles
You can generate `我` with the red circles with `test_graphics.py`

### graphics.txt makemeahanzi dataset
graphics.txt keys:
character: The Unicode character for this glyph. Required.

strokes: List of SVG path data for each stroke of this character, ordered by proper stroke order. Each stroke is laid out on a 1024x1024 size coordinate system where:

The upper-left corner is at position (0, 900).
The lower-right corner is at position (1024, -124).
Note that the y-axes DECREASES as you move downwards, which is strage! To display these paths properly, you should hide render them as follows:

<svg viewBox="0 0 1024 1024">
  <g transform="scale(1, -1) translate(0, -900)">
    <path d="STROKE[0] DATA GOES HERE"></path>
    <path d="STROKE[1] DATA GOES HERE"></path>
    ...
  </g>
</svg>
medians: A list of stroke medians, in the same coordinate system as the SVG paths above. These medians can be used to produce a rough stroke-order animation, although it is a bit tricky. Each median is a list of pairs of integers. This list will be as long as the strokes list.