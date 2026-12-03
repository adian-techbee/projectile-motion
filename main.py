from app.physics.physics import (
    Projectile,
    calculate_projectile_motion,
    generate_trajectory,
    velocity_at_time,
)

if __name__ == "__main__":
    initial_velocity = float(input("Enter initial velocity (m/s): "))
    angle = float(input("Enter launch angle (degrees): "))
    y_initial = float(input("Enter initial height (m): "))
    gravity = float(input("Enter gravity: "))

    proj = Projectile(
        initial_velocity=initial_velocity,
        angle=angle,
        y_initial=y_initial,
        gravity=gravity,
    )

    flight_time, max_height, horizontal_range = calculate_projectile_motion(proj)
    vx_impact, vy_impact, impact_speed = velocity_at_time(proj, flight_time)

    print(f"\nFlight time:  {flight_time:.2f} s")
    print(f"Max height:   {max_height:.2f} m")
    print(f"Range:        {horizontal_range:.2f} m")
    print(f"Impact speed: {impact_speed:.2f} m/s")

    print("\nTrajectory:")
    print(f"{'Time (s)':>10} | {'X (m)':>10} | {'Y (m)':>10}")
    print("-" * 36)
    for t, x, y in generate_trajectory(proj, dt=0.5):
        print(f"{t:10.2f} | {x:10.2f} | {y:10.2f}")