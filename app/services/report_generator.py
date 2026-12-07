import csv
import os
from pathlib import Path

from fpdf import FPDF
from app.services.csv_logger import DEFAULT_LOG_PATH, get_summary

REPORT_DIR = Path(__file__).resolve().parents[2] / "report"
DEFAULT_IMAGE_PATH = REPORT_DIR / "trajectory.png"
DEFAULT_PDF_PATH = REPORT_DIR / "launch_report.pdf"


def _format_logged_value(row: dict[str, str | None], name: str, unit: str) -> str:
    value = row.get(name)
    if value is None or not value.strip():
        return "not recorded"
    return f"{float(value):.2f} {unit}"


def _add_calculation_details(pdf: FPDF, csv_file: str | Path) -> None:
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 10, "Launch Calculation Details", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)

    pdf.set_font("Helvetica", "", 10)
    pdf.multi_cell(
        0,
        6,
        "Ideal-motion equations: vx0 = v0*cos(theta); vy0 = v0*sin(theta); "
        "flight time = (vy0 + sqrt(vy0^2 + 2*g*y0))/g; "
        "maximum height = y0 + vy0^2/(2*g) when vy0 > 0; "
        "range = vx0*flight_time; "
        "impact speed = sqrt(vx0^2 + (vy0 - g*flight_time)^2).",
        new_x="LMARGIN",
    )
    pdf.multi_cell(
        0,
        6,
        "The results below are the values recorded when each launch was run. "
        "The current CSV does not record whether drag or wind was enabled, "
        "so the equations above describe the ideal model and may not reproduce "
        "results from drag or wind runs.",
        new_x="LMARGIN",
    )
    pdf.ln(3)

    with Path(csv_file).open(newline="", encoding="utf-8") as file:
        launches = list(csv.DictReader(file))

    if not launches:
        pdf.cell(
            0,
            8,
            "No launch calculation records were found.",
            new_x="LMARGIN",
            new_y="NEXT",
        )
        return

    for index, launch in enumerate(launches, start=1):
        timestamp = launch.get("timestamp") or "timestamp not recorded"
        pdf.set_font("Helvetica", "B", 11)
        pdf.cell(
            0,
            8,
            f"Launch {index} - {timestamp}",
            new_x="LMARGIN",
            new_y="NEXT",
        )
        pdf.set_font("Helvetica", "", 10)
        pdf.multi_cell(
            0,
            6,
            "Inputs: "
            f"initial velocity {_format_logged_value(launch, 'initial_velocity', 'm/s')}; "
            f"angle {_format_logged_value(launch, 'angle', 'degrees')}; "
            f"initial height {_format_logged_value(launch, 'y_initial', 'm')}; "
            f"gravity {_format_logged_value(launch, 'gravity', 'm/s^2')}.",
            new_x="LMARGIN",
        )
        pdf.multi_cell(
            0,
            6,
            "Calculated results: "
            f"flight time {_format_logged_value(launch, 'flight_time', 's')}; "
            f"maximum height {_format_logged_value(launch, 'max_height', 'm')}; "
            f"horizontal range {_format_logged_value(launch, 'horizontal_range', 'm')}; "
            f"impact speed {_format_logged_value(launch, 'impact_speed', 'm/s')}.",
            new_x="LMARGIN",
        )
        pdf.ln(2)


def generate_report(
    csv_file: str | Path = DEFAULT_LOG_PATH,
    image_path: str | Path = DEFAULT_IMAGE_PATH,
    output_pdf: str | Path = DEFAULT_PDF_PATH,
):
    stats = get_summary(csv_file)

    pdf = FPDF()
    pdf.add_page()

    # Title
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(
        0,
        10,
        "Projectile Motion Lab Report",
        new_x="LMARGIN",
        new_y="NEXT",
        align="C",
    )
    pdf.ln(5)

    # Summary stats
    pdf.set_font("Helvetica", "", 12)
    pdf.cell(0, 8, f"Total Launches: {stats['total_launches']}", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 8, f"Longest Range: {stats['longest_range']} m", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 8, f"Highest Height: {stats['highest_height']} m", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 8, f"Average Flight Time: {stats['avg_flight_time']} s", new_x="LMARGIN", new_y="NEXT")

    # Trajectory graph
    pdf.ln(8)
    if os.path.exists(image_path):
        pdf.image(str(image_path), w=170)
    else:
        pdf.cell(0, 8, "Graph image not found.", new_x="LMARGIN", new_y="NEXT")

    _add_calculation_details(pdf, csv_file)

    Path(output_pdf).parent.mkdir(parents=True, exist_ok=True)
    pdf.output(output_pdf)
    print(f"Report saved to {output_pdf}")


if __name__ == "__main__":
    generate_report()
