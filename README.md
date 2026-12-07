# Projectile Motion Simulator

A Python desktop app and API for projectile motion. It calculates and plots trajectories, records launches to CSV, exports PDF reports, and supports ideal motion, quadratic air resistance, and optional current wind data from Open-Meteo.

The default simulation assumes constant gravity with no air resistance or wind. The drag model assumes a spherical projectile, fixed air density of $1.225\ \text{kg/m}^3$, and ignores vertical wind. Wind is resolved to its east-west component, with positive $x$ pointing east. These are simplified models, not validated real-world predictions.

In the GUI, enable **Air resistance** and supply the object's mass, diameter, and drag coefficient. The displayed defaults are an approximate baseball example. **Use live wind** fetches current conditions for the entered latitude and longitude; with drag enabled, the wind affects the air-relative velocity. The GUI uses the shared physics code directly and does not require the FastAPI server to be running.

## Install

Requires Python 3.10+ and Tk support for the desktop GUI.

```powershell
python -m pip install -r requirements.txt
```

## Run

Desktop app:

```powershell
python -m GUI.gui
```

Command-line simulator:

```powershell
python main.py
```

API:

```powershell
python -m uvicorn app.main:app --reload
```

Initialize the database before using the simulations endpoints:

```powershell
python -m alembic upgrade head
```

Set `DATABASE_URL` before running the migration or app to use a different database. The default is `sqlite:///./projectile_motion.db`.

The API endpoints are:

- `POST /projectile_motion` accepts `initial_velocity`, `angle`, and optional `y_initial` and `gravity`. It returns an ideal-physics trajectory.
- `POST /projectile_motion/target` accepts `initial_velocity`, `target_distance`, and optional `y_initial` and `gravity`. It returns the upward launch angle solution(s) and their ideal trajectories, or an empty solution list when the target is unreachable.
- `POST /projectile_motion/weather` accepts launch inputs plus `latitude` and `longitude`. It fetches current wind from Open-Meteo and returns the trajectory with approximate east-west drift, without drag.
- `POST /projectile_motion/realistic` accepts launch inputs, required `mass_kg` and `diameter_m`, optional `drag_coefficient` (default `0.47`), and optional `latitude`/`longitude` together. It calculates quadratic drag and adds live east-west wind when coordinates are supplied. It returns `502` if the weather provider is unavailable.
- `POST /simulations/` creates and saves a simulation.
- `GET /simulations/` lists saved simulations.
- `GET /simulations/{simulation_id}` retrieves a saved simulation.
- `PATCH /simulations/{simulation_id}` updates launch inputs and recalculates the result.
- `DELETE /simulations/{simulation_id}` deletes a saved simulation.
- `POST /simulations/run` is an alias for creating a saved simulation.

## Physics formulas and numerical models

The simulator uses SI units: metres, seconds, metres per second, kilograms, and metres per second squared. Launch angles are supplied in degrees and converted to radians for trigonometric calculations. The coordinate system has positive $x$ in the launch direction (east for the wind model) and positive $y$ upward, so gravity acts in the $-y$ direction.

| Symbol | Meaning | Unit |
|---|---|---|
| $v_0$ | Initial speed | m/s |
| $\theta$ | Launch angle above horizontal | rad (entered in degrees) |
| $y_0$ | Initial height | m |
| $g$ | Gravitational acceleration | m/s² |
| $m$ | Projectile mass | kg |
| $d$ | Projectile diameter | m |
| $C_d$ | Drag coefficient | dimensionless |
| $\rho$ | Air density | kg/m³ |
| $w$ | Eastward wind component | m/s |

### Ideal projectile motion

The initial velocity components are

$$
v_{x0} = v_0 \cos\theta, \qquad v_{y0} = v_0 \sin\theta
$$

With no air resistance or wind, the position at time $t$ is

$$
\begin{aligned}
x(t) &= v_{x0}\, t \\
y(t) &= y_0 + v_{y0}\, t - \tfrac{1}{2} g\, t^2
\end{aligned}
$$

The positive time at which the projectile reaches ground level ($y = 0$) is

$$
t_f = \frac{v_{y0} + \sqrt{v_{y0}^2 + 2 g\, y_0}}{g}
$$

The maximum height, horizontal range, and impact velocity follow from it:

$$
\begin{aligned}
H_{\max} &= \begin{cases} y_0 + \dfrac{v_{y0}^2}{2g}, & v_{y0} > 0 \\[6pt] y_0, & \text{otherwise} \end{cases} \\[4pt]
R &= v_{x0}\, t_f \\
v_{x,\text{impact}} &= v_{x0} \\
v_{y,\text{impact}} &= v_{y0} - g\, t_f \\
v_{\text{impact}} &= \sqrt{v_{x,\text{impact}}^2 + v_{y,\text{impact}}^2}
\end{aligned}
$$

The ideal trajectory is evaluated at regular time steps and includes an exact final point at $t = t_f$ with $y = 0$.

### Quadratic air resistance

The drag model assumes a spherical projectile with diameter $d$, mass $m$, drag coefficient $C_d$, and constant air density $\rho$ (default $1.225\ \text{kg/m}^3$). The frontal area and drag factor are

$$
A_{\text{front}} = \pi \left(\frac{d}{2}\right)^2, \qquad k = \frac{\rho\, C_d\, A_{\text{front}}}{2m}
$$

For projectile velocity $(v_x, v_y)$ and eastward wind speed $w$, vertical wind is ignored and the air-relative velocity is

$$
v_{x,\text{rel}} = v_x - w, \qquad |v_{\text{rel}}| = \sqrt{v_{x,\text{rel}}^2 + v_y^2}
$$

The equations of motion are

$$
\begin{aligned}
\frac{dx}{dt} &= v_x, & \frac{dy}{dt} &= v_y \\[4pt]
\frac{dv_x}{dt} &= -k\, |v_{\text{rel}}|\, v_{x,\text{rel}}, & \frac{dv_y}{dt} &= -g - k\, |v_{\text{rel}}|\, v_y
\end{aligned}
$$

The state $(x, y, v_x, v_y)$ is integrated with the fourth-order Runge-Kutta (RK4) method using a default time step of $\Delta t = 0.01\ \text{s}$. When a step crosses the ground, the implementation linearly interpolates within that step to estimate impact time, position, and velocity. This is a numerical approximation; the drag equations have no closed-form solution comparable to the ideal case.

### Wind conversion and drift

Open-Meteo provides a wind speed $s$ in metres per second and a direction $\varphi$ in degrees, measured clockwise from north as the direction the wind comes from. The eastward component is

$$
w = -s \sin\varphi
$$

The weather-only endpoint applies a simplified constant-wind drift to ideal motion:

$$
\begin{aligned}
x_{\text{wind}}(t) &= x_{\text{ideal}}(t) + w\, t \\
\Delta x_{\text{wind}} &= w\, t_f \\
x_{\text{disp}} &= R_{\text{ideal}} + \Delta x_{\text{wind}}
\end{aligned}
$$

This calculation does not include aerodynamic drag. The realistic endpoint instead uses the eastward component $w$ in the air-relative velocity of the quadratic drag model. Both models ignore north-south and vertical wind.

## Targeting mode

Targeting mode calculates the launch angle or angles needed to land at a specified horizontal distance. It supports ideal projectile motion only: constant gravity, no air resistance, and no wind.

### API

`POST /projectile_motion/target`

Request body:

```json
{
  "initial_velocity": 25.0,
  "target_distance": 40.0,
  "y_initial": 0.0,
  "gravity": 9.81
}
```

`initial_velocity` must be finite and positive, `target_distance` finite and positive, `y_initial` finite and non-negative, and `gravity` finite and positive. `y_initial` defaults to `0.0`; `gravity` defaults to `9.81`.

For valid inputs, a reachable target returns HTTP `200` with `reachable: true` and one or two solutions. Each solution contains the launch angle in degrees, flight time, maximum height, calculated horizontal range, and trajectory points (`time`, `x`, `y`). An unreachable target returns HTTP `200` with `reachable: false` and an empty `solutions` list; it is a valid request with no physical solution, not a request-validation error. Invalid inputs should use FastAPI/Pydantic validation responses.

Abbreviated example response for the request above (intermediate trajectory points omitted for readability):

```json
{
  "reachable": true,
  "solutions": [
    {
      "angle_degrees": 19.45,
      "flight_time_s": 1.70,
      "max_height_m": 3.53,
      "horizontal_range_m": 40.0,
      "trajectory": [
        {"time": 0.0, "x": 0.0, "y": 0.0},
        {"time": 1.70, "x": 40.0, "y": 0.0}
      ]
    },
    {
      "angle_degrees": 70.55,
      "flight_time_s": 4.81,
      "max_height_m": 28.32,
      "horizontal_range_m": 40.0,
      "trajectory": [
        {"time": 0.0, "x": 0.0, "y": 0.0},
        {"time": 4.81, "x": 40.0, "y": 0.0}
      ]
    }
  ]
}
```

When two solutions exist, they are returned in ascending angle order (low arc first). The GUI's **Find Target Angles** action uses the same solver and plots the returned trajectories together. Targeting supports ideal motion only; disable air resistance and live wind before using it.

### Solver

For a target at ground level, let $x$ be the positive target distance, $v$ the launch speed, $y_0$ the initial height, $g$ gravity, and $\theta$ the launch angle. Ideal projectile motion gives

$$
y(x) = y_0 + x \tan\theta - \frac{g\, x^2}{2 v^2 \cos^2\theta}
$$

Substitute $u = \tan\theta$ and use $\dfrac{1}{\cos^2\theta} = 1 + u^2$. Setting $y(x) = 0$ and defining

$$
A = \frac{g\, x^2}{2 v^2}
$$

gives the quadratic

$$
A\, u^2 - x\, u + (A - y_0) = 0
$$

with discriminant and roots

$$
\Delta = x^2 - 4A\,(A - y_0), \qquad u = \frac{x \pm \sqrt{\Delta}}{2A}, \qquad \theta = \arctan u
$$

Keep only finite roots that produce upward launch angles in the range $0 \le \theta < 90^\circ$. A negative discriminant ($\Delta < 0$) means the target is unreachable; a zero discriminant ($\Delta = 0$) gives one tangent solution; a positive discriminant may produce two valid angles. Use a floating-point tolerance near zero when classifying the discriminant. For each angle, construct a `Projectile` and reuse the existing calculation and trajectory-generation functions rather than duplicating the motion equations.

### Verification criteria

- For a same-level launch ($y_0 = 0$), a reachable target below maximum range returns two distinct angles, and both generated trajectories land at the requested distance within a documented numeric tolerance.
- A target at maximum range returns one angle.
- An unreachable target returns no solutions.
- Nonzero launch height is handled correctly; depending on target distance, this may produce one or two valid upward-angle solutions.
- Zero or negative speed/distance, non-finite values, and invalid gravity are rejected as invalid input.
- API tests cover both reachable and unreachable responses; physics tests exercise the solver independently of FastAPI.

## CSV and PDF reports

The GUI appends completed launches and angle comparisons to
`launches/launches.csv`. **Export PDF** writes `report/launch_report.pdf` and
the current graph to `report/trajectory.png`. The PDF contains aggregate
statistics, the graph, and a calculation-details page with each logged
launch's inputs and recorded results, along with the ideal-motion equations.

The CSV currently does not record whether drag or wind was enabled or the
associated model parameters. The report therefore identifies the equations as
the ideal model and displays recorded result values without claiming they can
be reproduced from the stored inputs for drag or wind runs.

## Tests

```powershell
python -m pytest
```
