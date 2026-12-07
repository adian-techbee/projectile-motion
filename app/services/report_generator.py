import os
from pathlib import Path
from fpdf import FPDF
from app.services.csv_logger import DEFAULT_LOG_PATH, get_summary

REPORT_DIR = Path(__file__).resolve().parents[2] / "report"
DEFAULT_IMAGE_PATH = REPORT_DIR / "trajectory.png"
DEFAULT_PDF_PATH = REPORT_DIR / "launch_report.pdf"

def generate_report(
    csv_file: str | Path = DEFAULT_LOG_PATH,
    image_path: str | Path = DEFAULT_IMAGE_PATH,
    output_pdf: str | Path = DEFAULT_PDF_PATH,
):
    stats = get_summary(csv_file)

    pdf = FPDF()
    pdf.add_page()

    # Title
    pdf.set_font("Arial", "B", 16)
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
    pdf.set_font("Arial", "", 12)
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

    Path(output_pdf).parent.mkdir(parents=True, exist_ok=True)
    pdf.output(output_pdf)
    print(f"Report saved to {output_pdf}")


if __name__ == "__main__":
    generate_report()
