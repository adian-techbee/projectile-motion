# Projectile Motion Simulator

A Python desktop app and API for ideal projectile motion. It calculates and plots trajectories, records launches to CSV, exports PDF reports, and provides a small ML trajectory predictor.

The physics assumes constant gravity and no air resistance or wind. The ML model is trained and scored on simulated trajectories from the same physics model; its accuracy is not a measure of real-world performance.

## Install

Requires Python 3.10+ and Tk support for the desktop GUI.

```powershell
python -m pip install -r requirements.txt
```

## Run

Desktop app:

```powershell
python GUI\gui.py
```

Command-line simulator:

```powershell
python main.py
```

API:

```powershell
python -m uvicorn app.main:app --reload
```

`POST /projectile_motion` accepts `initial_velocity`, `angle`, and optional `y_initial` and `gravity`. It returns a predicted trajectory and held-out ML accuracy. `GET /projectile_motion/evaluate` returns the accuracy metrics on its own.

## Tests

```powershell
python -m pytest
```
