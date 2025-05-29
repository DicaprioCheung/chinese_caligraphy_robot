import numpy as np
import matplotlib.pyplot as plt
import imageio

def hermite_curve(p0, p1, v0, v1, t):
    """Calculate the Hermite curve points."""
    h00 = 2 * t**3 - 3 * t**2 + 1
    h01 = -2 * t**3 + 3 * t**2
    h10 = t**3 - 2 * t**2 + t
    h11 = t**3 - t**2
    return h00 * p0 + h01 * p1 + h10 * v0 + h11 * v1

def create_frames(p0, p1, v0, v1, num_frames=100):
    frames = []
    t_values = np.linspace(0, 1, num_frames)

    for t in t_values:
        point = hermite_curve(p0, p1, v0, v1, t)
        
        plt.figure(figsize=(6, 6))
        
        # Draw the control points
        plt.plot([p0[0], p1[0]], [p0[1], p1[1]], 'ro')  # Control points
        plt.quiver(p0[0], p0[1], v0[0], v0[1], angles='xy', scale_units='xy', scale=5, color='b')
        plt.quiver(p1[0], p1[1], v1[0], v1[1], angles='xy', scale_units='xy', scale=5, color='b')

        # Draw the trajectory with a red dot
        plt.plot(point[0], point[1], 'ro', markersize=5)  # Current point on the curve

        # Draw the entire trajectory
        trajectory_x = [hermite_curve(p0, p1, v0, v1, t_val)[0] for t_val in t_values]
        trajectory_y = [hermite_curve(p0, p1, v0, v1, t_val)[1] for t_val in t_values]
        plt.plot(trajectory_x, trajectory_y, color='gray', alpha=0.5)  # Trajectory line

        # Draw the entire trajectory
        trajectory_x = [hermite_curve(p0, p1, v0, v1, t_val)[0] for t_val in t_values if t_val <= t]
        trajectory_y = [hermite_curve(p0, p1, v0, v1, t_val)[1] for t_val in t_values if t_val <= t]
        plt.plot(trajectory_x, trajectory_y, color='red', )  # Trajectory line

        plt.xlim(-0.75, 1.5)
        plt.ylim(-0.75, 1.0)
        plt.title(f'Hermite Curve at t={t:.2f}')
        # plt.grid()
        plt.axis('off')
        
        # Save the current frame
        filename = f'hermite_curve_frames/frame_{int(t * 100)}.png'
        plt.savefig(filename, dpi=300)
        plt.close()

        frames.append(imageio.imread(filename))

    return frames

def save_gif(frames, filename='hermite_curve_animation.gif'):
    imageio.mimsave(filename, frames, duration=0.01, loop = 0)

# Control points
p0 = np.array([0, 0])  # Start point
p1 = np.array([1, 0])  # End point
v0 = np.array([-3, 0])  # Start tangent
v1 = np.array([0, -3])  # End tangent

# Generate frames and save as GIF
frames = create_frames(p0, p1, v0, v1, 100)
save_gif(frames, filename='hermite_curve_animation.gif')