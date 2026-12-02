# Projectile Motion Simulator

A Python project for calculating and visualizing ideal projectile motion. It currently provides a desktop simulator and command-line calculation flow. The project is being structured to grow into a REST API with persistent simulation records and optional weather data.

## Current features

- Calculate flight time, maximum height, horizontal range, and impact speed.
- Generate trajectory points for plotting or display.
- Use the Tkinter desktop GUI to run a launch and compare two launch angles.
- Save launch data to CSV and export a PDF lab report.

The current physics model assumes constant gravity and does not model air resistance or wind.

## Project structure

```text
app/
  api/           REST endpoints (planned)
  models/        Database models (planned)
  physics/       Projectile motion calculations
  repositories/  Database access layer (planned)
  schemas/       API input/output validation (planned)
  services/      Application services and existing reporting helpers
GUI/             Tkinter desktop interface
migrations/      Database migrations (planned)
tests/           Automated tests
main.py          Command-line entry point
requirements.txt Python dependencies
```

## Requirements

- Python 3.10 or newer
- Tk support for the desktop GUI (usually included with Python)

Install the project's Python packages from the project directory:

```powershell
python -m pip install -r requirements.txt
```

## Running the current application

Launch the desktop interface:

```powershell
python GUI\gui.py
```

The GUI lets you enter an initial velocity, launch angle, starting height, and gravity. Use **Launch** to animate one trajectory or **Compare Angles** to compare two angles with the same other inputs. Launch records are written to CSV; the interface can save a graph or export a PDF report.

The command-line entry point is in `main.py`. The API described below is a project roadmap and is not yet implemented.

## Planned API and architecture

The REST API will manage saved simulations:

| Method | Endpoint | Purpose |
|---|---|---|
| `POST` | `/simulations` | Calculate and save a simulation |
| `GET` | `/simulations` | List saved simulations |
| `GET` | `/simulations/{id}` | Retrieve a saved simulation |
| `PUT` or `PATCH` | `/simulations/{id}` | Update its inputs and recalculate results |
| `DELETE` | `/simulations/{id}` | Delete a saved simulation |
| `GET` | `/simulations/{id}/trajectory` | Retrieve trajectory points |

Planned tools:

- **FastAPI and Uvicorn** for the REST API.
- **SQLAlchemy** for database access and **Alembic** for migrations.
- **SQLite** as a simple initial database; PostgreSQL can be considered for deployment.
- **HTTPX** to request weather data from **Open-Meteo**.
- **Pytest** for automated tests.

A simulation record is expected to contain its launch inputs, calculated results, an identifier, and creation time. If a location is provided, the service may also save a timestamped weather snapshot. Initially, weather will be contextual information only; it will not change the trajectory calculation.

The intended request flow is:

```text
API route -> schema validation -> service -> physics calculations
                                      -> repository -> database
```

Keep the physics calculations independent of the API and database. API routes should delegate application work to services, and repositories should own database operations.

## Development roadmap

1. Define the simulation data model and API request/response shapes.
2. Configure the database and create the initial migration.
3. Implement and test simulation CRUD endpoints.
4. Connect the API service to the existing physics calculations.
5. Add optional Open-Meteo weather lookup for simulations with a location.
6. Add tests for API behavior, persistence, validation, and weather-provider errors.

## Testing

Run the test suite with:

```powershell
python -m pytest
```

