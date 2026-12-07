import math
import tkinter as tk
from tkinter import filedialog, messagebox
from app.services.report_generator import (
    DEFAULT_IMAGE_PATH,
    DEFAULT_PDF_PATH,
    REPORT_DIR,
    generate_report,
)
from matplotlib.backends._backend_tk import NavigationToolbar2Tk
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure


from app.physics import physics
from app.services import csv_logger
from app.services.weather_service import (
    WeatherServiceError,
    WindObservation,
    get_current_wind,
)


def get_trajectory_points(proj: physics.Projectile, steps: int = 120):
    flight_time, _, horizontal_range = physics.calculate_projectile_motion(proj)
    if flight_time <= 0:
        return [0.0], [0.0], [proj.y_initial]

    dt = flight_time / steps
    ts = []
    xs = []
    ys = []

    for t, x, y in physics.generate_trajectory(proj, dt=dt):
        ts.append(t)
        xs.append(x)
        ys.append(max(y, 0.0))

    if not xs or xs[-1] < horizontal_range:
        ts.append(flight_time)
        xs.append(horizontal_range)
        ys.append(0.0)

    return ts, xs, ys


def calculate_launch_result(
    projectile: physics.Projectile,
    *,
    air_resistance: bool = False,
    mass_kg: float | None = None,
    diameter_m: float | None = None,
    drag_coefficient: float = 0.47,
    wind: WindObservation | None = None,
) -> tuple[list[tuple[float, float, float]], float, float, float, float]:
    if air_resistance:
        if mass_kg is None or diameter_m is None:
            raise ValueError("Mass and diameter are required for air resistance.")
        result = physics.simulate_with_air_resistance(
            projectile,
            mass_kg=mass_kg,
            diameter_m=diameter_m,
            drag_coefficient=drag_coefficient,
            wind_east_m_s=wind.eastward_component_m_s if wind is not None else 0.0,
        )
        return (
            list(result.trajectory),
            result.flight_time_s,
            result.max_height_m,
            result.horizontal_displacement_m,
            result.impact_speed_m_s,
        )

    times, xs, ys = get_trajectory_points(projectile)
    flight_time, max_height, horizontal_displacement = (
        physics.calculate_projectile_motion(projectile)
    )
    if wind is not None:
        eastward_wind = wind.eastward_component_m_s
        xs = [x + eastward_wind * time for time, x in zip(times, xs)]
        horizontal_displacement += eastward_wind * flight_time

    _, _, impact_speed = physics.velocity_at_time(projectile, flight_time)
    points = list(zip(times, xs, ys))
    return points, flight_time, max_height, horizontal_displacement, impact_speed


def setup_empty_axes(ax):
    ax.clear()
    ax.axhline(0, color="black", linewidth=1)
    ax.set_title("Projectile Trajectory")
    ax.set_xlabel("Horizontal Distance X (m)")
    ax.set_ylabel("Height Y (m)")
    ax.set_xlim(0, 50)
    ax.set_ylim(0, 25)
    ax.grid(True, linestyle="--", alpha=0.5)


def create_gui():
    window = tk.Tk()
    window.title("Projectile Motion Simulator")
    window.geometry("950x750")

    after_id = None

    title_label = tk.Label(
        window,
        text="Projectile Motion Simulator",
        font=("Arial", 18, "bold"),
    )
    title_label.pack(pady=(12, 4))

    stats_label = tk.Label(
        window,
        text="Enter launch parameters below and click Launch.",
        font=("Consolas", 11),
        fg="#1f2937",
    )
    stats_label.pack(pady=(0, 8))

    # Embed Matplotlib Figure inside Tkinter
    fig = Figure(figsize=(8.5, 5.0), dpi=100)
    ax = fig.add_subplot(111)
    setup_empty_axes(ax)

    canvas = FigureCanvasTkAgg(fig, master=window)
    canvas.get_tk_widget().pack(fill="both", expand=True, padx=20)

    toolbar = NavigationToolbar2Tk(canvas, window)
    toolbar.update()

    # Bottom user input bar
    bottom_frame = tk.Frame(window)
    bottom_frame.pack(side="bottom", fill="x", padx=20, pady=15)
    input_frame = tk.Frame(bottom_frame)
    input_frame.pack(pady=(0, 8))
    target_input_frame = tk.Frame(bottom_frame)
    target_input_frame.pack(pady=(0, 8))
    target_distance_field = "Target distance (m):"
    tk.Label(
        target_input_frame,
        text=target_distance_field,
        font=("Arial", 10),
    ).pack(side="left", padx=(8, 2))
    target_distance_entry = tk.Entry(target_input_frame, width=10, font=("Arial", 10))
    target_distance_entry.pack(side="left", padx=(0, 8))
    button_frame = tk.Frame(bottom_frame)
    button_frame.pack()

    first_angle_field = "Angle 1 (deg):"
    second_angle_field = "Angle 2 (deg):"
    field_names = [
        "Velocity (m/s):",
        first_angle_field,
        second_angle_field,
        "Height (m):",
        "Gravity (m/s²):",
    ]
    entries = {target_distance_field: target_distance_entry}

    for label_text in field_names:
        lbl = tk.Label(input_frame, text=label_text, font=("Arial", 10))
        lbl.pack(side="left", padx=(8, 2))

        ent = tk.Entry(input_frame, width=8, font=("Arial", 10))
        ent.pack(side="left", padx=(0, 8))
        entries[label_text] = ent

    advanced_defaults = {
        "Mass (kg):": "0.145",
        "Diameter (m):": "0.074",
        "Drag coefficient:": "0.47",
        "Latitude:": "",
        "Longitude:": "",
    }
    advanced_entries = {}
    model_options_frame = tk.Frame(bottom_frame)
    model_options_frame.pack(pady=(0, 4))
    air_resistance_var = tk.BooleanVar(value=False)
    wind_var = tk.BooleanVar(value=False)
    tk.Checkbutton(
        model_options_frame,
        text="Air resistance",
        variable=air_resistance_var,
    ).pack(side="left", padx=8)
    tk.Checkbutton(
        model_options_frame,
        text="Use live wind",
        variable=wind_var,
    ).pack(side="left", padx=8)

    advanced_input_frame = tk.Frame(bottom_frame)
    advanced_input_frame.pack(pady=(0, 8))
    for label_text, default_value in advanced_defaults.items():
        label = tk.Label(advanced_input_frame, text=label_text, font=("Arial", 9))
        label.pack(side="left", padx=(6, 2))
        entry = tk.Entry(advanced_input_frame, width=8, font=("Arial", 9))
        entry.insert(0, default_value)
        entry.pack(side="left", padx=(0, 6))
        advanced_entries[label_text] = entry

    tk.Label(
        bottom_frame,
        text=(
            "Drag values default to a baseball example; air density is fixed at "
            "1.225 kg/m³. Wind uses the east-west component."
        ),
        font=("Arial", 8),
        fg="#4b5563",
    ).pack(pady=(0, 6))

    def cancel_animation():
        nonlocal after_id
        if after_id is not None:
            window.after_cancel(after_id)
            after_id = None

    def read_number(name):
        try:
            entry = entries.get(name, advanced_entries.get(name))
            if entry is None:
                raise ValueError(f"Unknown input field: {name}")
            value = float(entry.get())
        except ValueError:
            raise ValueError(f"Enter a number for {name.rstrip(':')}.") from None
        if not math.isfinite(value):
            raise ValueError(f"Enter a finite number for {name.rstrip(':')}.")
        return value

    def read_simulation_options():
        air_resistance = air_resistance_var.get()
        use_wind = wind_var.get()
        try:
            mass_kg = read_number("Mass (kg):") if air_resistance else None
            diameter_m = read_number("Diameter (m):") if air_resistance else None
            drag_coefficient = (
                read_number("Drag coefficient:") if air_resistance else 0.47
            )
            wind = None
            if use_wind:
                latitude = read_number("Latitude:")
                longitude = read_number("Longitude:")
                stats_label.config(text="Fetching current wind from Open-Meteo...")
                window.update_idletasks()
                wind = get_current_wind(latitude, longitude)
            return air_resistance, mass_kg, diameter_m, drag_coefficient, wind
        except (ValueError, WeatherServiceError) as err:
            messagebox.showerror("Simulation Error", str(err))
            return None

    def read_launches(*angle_fields):
        try:
            v = read_number("Velocity (m/s):")
            y0 = read_number("Height (m):")
            g = read_number("Gravity (m/s²):")

            if g <= 0:
                raise ValueError("Gravity must be greater than 0.")
            if v < 0:
                raise ValueError("Initial velocity cannot be negative.")
            if y0 < 0:
                raise ValueError("Initial height cannot be negative.")

            return [
                physics.Projectile(initial_velocity=v, angle=read_number(field), y_initial=y0, gravity=g)
                for field in angle_fields
            ]
        except ValueError as err:
            messagebox.showerror("Invalid Input", f"Please check your inputs:\n{err}")
            return []

    def run_simulation():
        nonlocal after_id
        launches = read_launches(first_angle_field)
        if not launches:
            return
        options = read_simulation_options()
        if options is None:
            return
        cancel_animation()
        proj = launches[0]
        v, angle, y0, g = proj.initial_velocity, proj.angle, proj.y_initial, proj.gravity

        air_resistance, mass_kg, diameter_m, drag_coefficient, wind = options
        try:
            points, flight_time, max_height, horizontal_range, impact_speed = (
                calculate_launch_result(
                    proj,
                    air_resistance=air_resistance,
                    mass_kg=mass_kg,
                    diameter_m=diameter_m,
                    drag_coefficient=drag_coefficient,
                    wind=wind,
                )
            )
        except ValueError as err:
            messagebox.showerror("Simulation Error", str(err))
            return

        csv_logger.log_launch(
            proj,
            metrics=(flight_time, max_height, horizontal_range, impact_speed),
        )
        ts, xs, ys = map(list, zip(*points))
        if air_resistance:
            peak_index = max(range(len(ys)), key=ys.__getitem__)
            x_peak = xs[peak_index]
        else:
            vx0, vy0 = physics.velocity_components(proj)
            peak_time = max(vy0 / g, 0.0)
            x_peak = vx0 * peak_time
            if wind is not None:
                x_peak += wind.eastward_component_m_s * peak_time
        mode = []
        if air_resistance:
            mode.append("air resistance")
        if wind is not None:
            mode.append("live wind")
        mode_label = " + ".join(mode) if mode else "ideal physics"

        # Lock axis bounds before animation starts so the chart stays steady
        ax.clear()
        ax.axhline(0, color="black", linewidth=1)
        ax.set_title(
            f"Trajectory — {mode_label} "
            f"(v₀ = {v} m/s, θ = {angle}°, y₀ = {y0} m, g = {g} m/s²)"
        )
        x_label = (
            "East-West Displacement X (m)"
            if wind is not None
            else "Horizontal Distance X (m)"
        )
        ax.set_xlabel(x_label)
        ax.set_ylabel("Height Y (m)")
        x_min, x_max = min(xs), max(xs)
        x_padding = max((x_max - x_min) * 0.1, 1.0)
        ax.set_xlim(min(0.0, x_min) - x_padding, max(0.0, x_max) + x_padding)
        ax.set_ylim(0, max(max_height * 1.15, 1.0))
        ax.grid(True, linestyle="--", alpha=0.5)

        (trail_line,) = ax.plot([], [], linewidth=2.5, color="#1f77b4", label="Path")
        (ball_marker,) = ax.plot([], [], "o", color="#ef4444", markersize=9, label="Projectile")
        ax.plot([x_peak], [max_height], "^", color="#10b981", markersize=8, label=f"Peak ({max_height:.2f} m)")
        ax.legend(loc="upper right")

        def animate_frame(idx: int):
            nonlocal after_id
            trail_line.set_data(xs[: idx + 1], ys[: idx + 1])
            ball_marker.set_data([xs[idx]], [ys[idx]])
            canvas.draw_idle()

            if idx < len(xs) - 1:
                stats_label.config(
                    text=(
                        f"In Flight   |   t = {ts[idx]:.2f} s   |   "
                        f"x = {xs[idx]:.2f} m   |   y = {ys[idx]:.2f} m"
                    )
                )
                after_id = window.after(16, animate_frame, idx + 1)
            else:
                after_id = None
                stats_label.config(
                    text=(
                        f"{mode_label}   |   Flight Time: {flight_time:.2f} s   |   "
                        f"Max Height: {max_height:.2f} m   |   "
                        f"Horizontal displacement: {horizontal_range:.2f} m   |   "
                        f"Impact Speed: {impact_speed:.2f} m/s"
                    )
                )

        animate_frame(0)

    def compare_angles():
        launches = read_launches(first_angle_field, second_angle_field)
        if not launches:
            return
        options = read_simulation_options()
        if options is None:
            return
        cancel_animation()
        setup_empty_axes(ax)
        ax.set_title("Launch Angle Comparison")
        air_resistance, mass_kg, diameter_m, drag_coefficient, wind = options
        results = []

        for proj in launches:
            try:
                result = calculate_launch_result(
                    proj,
                    air_resistance=air_resistance,
                    mass_kg=mass_kg,
                    diameter_m=diameter_m,
                    drag_coefficient=drag_coefficient,
                    wind=wind,
                )
            except ValueError as err:
                messagebox.showerror("Simulation Error", str(err))
                return
            results.append((proj, result))

        for (proj, result), line_style in zip(results, ("-", "--")):
            points, flight_time, max_height, horizontal_range, impact_speed = result
            _, xs, ys = zip(*points)
            ax.plot(
                xs,
                ys,
                linestyle=line_style,
                linewidth=2,
                label=(
                    f"{proj.angle:g}° · Range {horizontal_range:.2f} m · "
                    f"Peak {max_height:.2f} m · Flight {flight_time:.2f} s"
                ),
            )
            csv_logger.log_launch(
                proj,
                metrics=(flight_time, max_height, horizontal_range, impact_speed),
            )

        ax.autoscale()
        ax.legend()
        mode_label = "air resistance" if air_resistance else "ideal physics"
        if wind is not None:
            mode_label += " + live wind"
        stats_label.config(
            text=(
                f"Two launches compared using {mode_label} at the same "
                "speed, height, and gravity."
            )
        )
        canvas.draw_idle()

    def find_target_angles():
        if air_resistance_var.get() or wind_var.get():
            messagebox.showerror(
                "Targeting Error",
                "Targeting currently supports ideal motion only. "
                "Disable air resistance and live wind first.",
            )
            return

        try:
            initial_velocity = read_number("Velocity (m/s):")
            target_distance = read_number(target_distance_field)
            y_initial = read_number("Height (m):")
            gravity = read_number("Gravity (m/s²):")
            if initial_velocity <= 0:
                raise ValueError("Initial velocity must be greater than 0.")
            if target_distance <= 0:
                raise ValueError("Target distance must be greater than 0.")
            if y_initial < 0:
                raise ValueError("Initial height cannot be negative.")
            if gravity <= 0:
                raise ValueError("Gravity must be greater than 0.")
            angles = physics.angle_solver(
                initial_velocity,
                target_distance,
                y_initial,
                gravity,
            )
        except (ValueError, OverflowError) as err:
            messagebox.showerror("Targeting Error", str(err))
            return

        cancel_animation()
        setup_empty_axes(ax)
        ax.set_title(f"Targeting {target_distance:g} m")
        if not angles:
            ax.axvline(
                target_distance,
                color="#ef4444",
                linestyle=":",
                label="Unreachable target",
            )
            ax.set_xlim(0, max(50, target_distance * 1.1))
            ax.legend()
            stats_label.config(
                text=f"No upward launch angle reaches {target_distance:g} m."
            )
            canvas.draw_idle()
            return

        for angle in angles:
            projectile = physics.Projectile(
                initial_velocity=initial_velocity,
                angle=angle,
                y_initial=y_initial,
                gravity=gravity,
            )
            flight_time, max_height, horizontal_range = (
                physics.calculate_projectile_motion(projectile)
            )
            step = flight_time / 120 if flight_time > 0 else 0.1
            points = list(physics.generate_trajectory(projectile, dt=step))
            _, xs, ys = zip(*points)
            ax.plot(
                xs,
                ys,
                linewidth=2,
                label=(
                    f"{angle:.2f}° | Range {horizontal_range:.2f} m | "
                    f"Peak {max_height:.2f} m | Flight {flight_time:.2f} s"
                ),
            )

        ax.axvline(
            target_distance,
            color="#4b5563",
            linestyle=":",
            label=f"Target {target_distance:g} m",
        )
        ax.autoscale()
        ax.set_xlim(left=0)
        ax.legend()
        stats_label.config(
            text=(
                f"Target reachable at "
                f"{', '.join(f'{angle:.2f}°' for angle in angles)} "
                "(ideal motion)."
            )
        )
        canvas.draw_idle()

    def reset_simulator():
        cancel_animation()
        for name in field_names:
            entries[name].delete(0, tk.END)
        entries[target_distance_field].delete(0, tk.END)
        for name, default_value in advanced_defaults.items():
            advanced_entries[name].delete(0, tk.END)
            advanced_entries[name].insert(0, default_value)
        air_resistance_var.set(False)
        wind_var.set(False)
        setup_empty_axes(ax)
        canvas.draw_idle()
        stats_label.config(text="Enter launch parameters below and click Launch.")
        entries[field_names[0]].focus_set()

    reset_button = tk.Button(
        button_frame,
        text="Reset",
        font=("Arial", 10),
        command=reset_simulator,
        padx=10,
    )
    reset_button.pack(side="right", padx=(6, 0))

    launch_button = tk.Button(
        button_frame,
        text="Launch",
        font=("Arial", 10, "bold"),
        bg="#1f77b4",
        fg="white",
        command=run_simulation,
        padx=14,
    )
    launch_button.pack(side="right")

    compare_button = tk.Button(
        button_frame,
        text="Compare Angles",
        font=("Arial", 10),
        command=compare_angles,
        padx=14,
    )
    compare_button.pack(side="right", padx=(0, 6))

    target_button = tk.Button(
        button_frame,
        text="Find Target Angles",
        font=("Arial", 10),
        command=find_target_angles,
        padx=14,
    )
    target_button.pack(side="right", padx=(0, 6))

    def save_graph():
        file_path = filedialog.asksaveasfilename(
            defaultextension=".png",
            filetypes=[("PNG files", "*.png")],
        )
        if file_path:
            fig.savefig(file_path, dpi=150)
            messagebox.showinfo("Saved", f"Graph saved to:\n{file_path}")

    save_graphbutton = tk.Button(
        button_frame,
        text="Save Graph",
        font=("Arial", 10),
        command=save_graph,
        padx=18,
    )
    save_graphbutton.pack(side="right")

    def export_pdf():
        file_path = filedialog.asksaveasfilename(
            initialdir=REPORT_DIR,
            initialfile=DEFAULT_PDF_PATH.name,
            defaultextension=".pdf",
            filetypes=[("PDF files", "*.pdf")],
        )
        if not file_path:
            return

        try:
            DEFAULT_IMAGE_PATH.parent.mkdir(parents=True, exist_ok=True)
            fig.savefig(DEFAULT_IMAGE_PATH, dpi=150)
            generate_report(
                image_path=DEFAULT_IMAGE_PATH,
                output_pdf=file_path,
            )
            messagebox.showinfo("Exported", f"Lab report saved to:\n{file_path}")
        except FileNotFoundError:
            messagebox.showerror("Error", "No launch data found yet. Run a simulation first.")
        except Exception as e:
            messagebox.showerror("Error", f"Could not generate report:\n{e}")

    export_pdf_button = tk.Button(
        button_frame,
        text="Export PDF",
        font=("Arial", 10),
        command=export_pdf,
        padx=18,
    )
    export_pdf_button.pack(side="right", padx=(0, 8))

    window.bind("<Return>", lambda _event: run_simulation())
    entries[field_names[0]].focus_set()
    window.mainloop()


if __name__ == "__main__":
    create_gui()
