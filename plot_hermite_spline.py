import numpy as np
import matplotlib.pyplot as plt

def get_control_points():
    try:
        n = int(input("Enter the number of control points: "))
        points = []
        velocities = []

        for i in range(n):
            pos_input = input(f"Enter 3D position for control point {i + 1} (x y z): ")
            vel_input = input(f"Enter 3D velocity for control point {i + 1} (vx vy vz): ")
            
            position = list(map(float, pos_input.split()))
            velocity = list(map(float, vel_input.split()))
            
            if len(position) != 3 or len(velocity) != 3:
                raise ValueError("Position and velocity must have exactly 3 components each.")
            
            points.append(position)
            velocities.append(velocity)

        plot_hermite_spline(points, velocities)

    except Exception as e:
        print(f"Error: {e}")

def plot_hermite_spline(points, velocities):
    t = np.linspace(0, 1, 100)
    spline_points = []
    first_derivative = []
    second_derivative = []
    third_derivative = []
    curvature = []

    for i in range(len(points) - 1):
        p0 = np.array(points[i])
        p1 = np.array(points[i + 1])
        v0 = np.array(velocities[i])
        v1 = np.array(velocities[i + 1])

        h00 = lambda t: 2*t**3 - 3*t**2 + 1
        h10 = lambda t: t**3 - 2*t**2 + t
        h01 = lambda t: -2*t**3 + 3*t**2
        h11 = lambda t: t**3 - t**2

        dh00 = lambda t: 6*t**2 - 6*t
        dh10 = lambda t: 3*t**2 - 4*t + 1
        dh01 = lambda t: -6*t**2 + 6*t
        dh11 = lambda t: 3*t**2 - 2*t

        d2h00 = lambda t: 12*t - 6
        d2h10 = lambda t: 6*t - 4
        d2h01 = lambda t: -12*t + 6
        d2h11 = lambda t: 6*t - 2

        d3h00 = lambda t: 12
        d3h10 = lambda t: 6
        d3h01 = lambda t: -12
        d3h11 = lambda t: 6

        for ti in t:
            spline_point = (h00(ti) * p0 + h10(ti) * v0 +
                            h01(ti) * p1 + h11(ti) * v1)
            spline_points.append(spline_point)

            first_deriv = (dh00(ti) * p0 + dh10(ti) * v0 +
                            dh01(ti) * p1 + dh11(ti) * v1)
            first_derivative.append(first_deriv)

            second_deriv = (d2h00(ti) * p0 + d2h10(ti) * v0 +
                            d2h01(ti) * p1 + d2h11(ti) * v1)
            second_derivative.append(second_deriv)

            third_deriv = (d3h00(ti) * p0 + d3h10(ti) * v0 +
                           d3h01(ti) * p1 + d3h11(ti) * v1)
            third_derivative.append(third_deriv)

            # Calculate curvature
            first_deriv_np = np.array(first_deriv)
            second_deriv_np = np.array(second_deriv)
            cross_product = np.cross(first_deriv_np, second_deriv_np)
            curvature_value = np.linalg.norm(cross_product) / (np.linalg.norm(first_deriv_np) ** 3 if np.linalg.norm(first_deriv_np) != 0 else 1)
            curvature.append(curvature_value)

    spline_points = np.array(spline_points)
    first_derivative = np.array(first_derivative)
    second_derivative = np.array(second_derivative)
    third_derivative = np.array(third_derivative)
    curvature = np.array(curvature)

    # Plotting
    fig = plt.figure(figsize=(12, 8))
    
    # Spline Plot
    ax1 = fig.add_subplot(231, projection='3d')
    ax1.plot(spline_points[:, 0], spline_points[:, 1], spline_points[:, 2], label='Hermite Spline')
    ax1.scatter(*zip(*points), color='red', label='Control Points')
    ax1.quiver(*zip(*points), *zip(*velocities), length=0.1, color='blue', label='Tangents')
    ax1.set_title('Hermite Spline in 3D')
    ax1.set_xlabel('X')
    ax1.set_ylabel('Y')
    ax1.set_zlabel('Z')
    ax1.legend()

    # First Derivative Plot
    ax2 = fig.add_subplot(234, projection='3d')
    ax2.plot(first_derivative[:, 0], first_derivative[:, 1], first_derivative[:, 2], color='green', label='First Derivative')
    ax2.set_title('First Derivative')
    ax2.set_xlabel('X')
    ax2.set_ylabel('Y')
    ax2.set_zlabel('Z')
    ax2.legend()

    # Second Derivative Plot
    ax3 = fig.add_subplot(235, projection='3d')
    ax3.plot(second_derivative[:, 0], second_derivative[:, 1], second_derivative[:, 2], color='orange', label='Second Derivative')
    ax3.set_title('Second Derivative')
    ax3.set_xlabel('X')
    ax3.set_ylabel('Y')
    ax3.set_zlabel('Z')
    ax3.legend()

    # Third Derivative Plot
    ax4 = fig.add_subplot(236, projection='3d')
    ax4.plot(third_derivative[:, 0], third_derivative[:, 1], third_derivative[:, 2], color='purple', label='Third Derivative')
    ax4.set_title('Third Derivative')
    ax4.set_xlabel('X')
    ax4.set_ylabel('Y')
    ax4.set_zlabel('Z')
    ax4.legend()

    # Curvature Plot
    ax5 = fig.add_subplot(233)
    ax5.plot(np.linspace(0, 1, 100 * (len(points) - 1)), curvature, color='purple', label='Curvature')
    ax5.set_title('Curvature of the Spline')
    ax5.set_xlabel('Parameter t')
    ax5.set_ylabel('Curvature')
    ax5.legend()

    plt.tight_layout()
    plt.show()

if __name__ == '__main__':
    get_control_points()