# Projectile Motion Simulator

A Python desktop app and API for projectile motion. It calculates and plots trajectories, records launches to CSV, exports PDF reports, and supports ideal motion, quadratic air resistance, and optional current wind data from Open-Meteo.

The default simulation assumes constant gravity with no air resistance or wind. The drag model assumes a spherical projectile, fixed air density of 1.225 kg/m³, and ignores vertical wind. Wind is resolved to its east-west component, with positive X pointing east. These are simplified models, not validated real-world predictions.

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
- `POST /projectile_motion/weather` accepts launch inputs plus `latitude` and `longitude`. It fetches current wind from Open-Meteo and returns the trajectory with approximate east-west drift, without drag.
- `POST /projectile_motion/realistic` accepts launch inputs, required `mass_kg` and `diameter_m`, optional `drag_coefficient` (default `0.47`), and optional `latitude`/`longitude` together. It calculates quadratic drag and adds live east-west wind when coordinates are supplied. It returns `502` if the weather provider is unavailable.
- `POST /simulations/` creates and saves a simulation.
- `GET /simulations/` lists saved simulations.
- `GET /simulations/{simulation_id}` retrieves a saved simulation.
- `PATCH /simulations/{simulation_id}` updates launch inputs and recalculates the result.
- `DELETE /simulations/{simulation_id}` deletes a saved simulation.
- `POST /simulations/run` is an alias for creating a saved simulation.

## Tests

```powershell
python -m pytest
```
