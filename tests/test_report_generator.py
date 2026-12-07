import csv

from app.services import report_generator


def write_sample_log(path):
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=[
                "timestamp",
                "initial_velocity",
                "angle",
                "y_initial",
                "gravity",
                "flight_time",
                "max_height",
                "horizontal_range",
                "impact_speed",
            ],
        )
        writer.writeheader()
        writer.writerow(
            {
                "timestamp": "2026-12-07 12:00:00",
                "initial_velocity": 20,
                "angle": 45,
                "y_initial": 0,
                "gravity": 9.81,
                "flight_time": 2.88,
                "max_height": 10.19,
                "horizontal_range": 40.77,
                "impact_speed": 20,
            }
        )


class CapturingPDF:
    def __init__(self):
        self.content = []

    def add_page(self):
        pass

    def set_font(self, *args, **kwargs):
        pass

    def cell(self, *args, **kwargs):
        self.content.append(args[2])

    def multi_cell(self, *args, **kwargs):
        self.content.append(args[2])

    def ln(self, *args, **kwargs):
        pass

    def image(self, *args, **kwargs):
        pass

    def output(self, path):
        with open(path, "wb") as file:
            file.write(b"test pdf")


def test_report_includes_per_launch_inputs_and_calculated_results(
    tmp_path, monkeypatch
):
    log_path = tmp_path / "launches.csv"
    write_sample_log(log_path)

    pdf = CapturingPDF()
    monkeypatch.setattr(report_generator, "FPDF", lambda: pdf)
    output_path = tmp_path / "report" / "launch_report.pdf"

    report_generator.generate_report(
        csv_file=log_path,
        image_path=tmp_path / "missing.png",
        output_pdf=output_path,
    )

    report_text = "\n".join(pdf.content)
    assert output_path.exists()
    assert "Launch Calculation Details" in report_text
    assert "initial velocity 20.00 m/s" in report_text
    assert "angle 45.00 degrees" in report_text
    assert "flight time 2.88 s" in report_text
    assert "horizontal range 40.77 m" in report_text
    assert "drag or wind runs" in report_text


def test_report_generates_with_fpdf2(tmp_path):
    log_path = tmp_path / "launches.csv"
    write_sample_log(log_path)
    output_path = tmp_path / "report" / "launch_report.pdf"

    report_generator.generate_report(
        csv_file=log_path,
        image_path=tmp_path / "missing.png",
        output_pdf=output_path,
    )

    assert output_path.read_bytes().startswith(b"%PDF-")
