from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase import pdfmetrics
from reportlab.lib.utils import ImageReader
from reportlab.lib import colors
import pandas as pd
import io
import os
import zipfile

# ==========================================================
# SETTINGS
# ==========================================================

SHOW_GRID = False
EXCEL_PATH = "Sports Spark analysis lohegaon Final (Autosaved).xlsx"
BASE_OUTPUT_NAME = "Sports_Spark_Final_Report"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

width, height = A4
c = None  # Canvas will be created per student

# ==========================================================
# FONT REGISTRATION
# ==========================================================

pdfmetrics.registerFont(
    TTFont("Montserrat-Regular", os.path.join(BASE_DIR, "Montserrat-Regular.ttf"))
)
pdfmetrics.registerFont(
    TTFont("Montserrat-Bold", os.path.join(BASE_DIR, "Montserrat-Bold.ttf"))
)
pdfmetrics.registerFont(
    TTFont("Montserrat-SemiBold", os.path.join(BASE_DIR, "Montserrat-SemiBold.ttf"))
)

def sanitize_filename(name):
    """
    Create a safe filename from a student name for Windows.
    """
    invalid_chars = '<>:"/\\|?*'
    safe = "".join("_" if ch in invalid_chars else ch for ch in str(name))
    safe = "_".join(safe.split())  # normalize whitespace to single underscores
    return safe or "student"

# ==========================================================
# RATING COLOR MAP
# ==========================================================

RATING_COLORS = {
    "Basic": colors.HexColor("#E74C3C"),        # Red
    "Average": colors.HexColor("#F39C12"),      # Orange
    "Good": colors.HexColor("#2ECC71"),         # Green
    "Outstanding": colors.HexColor("#1ABC9C")   # Teal
}

# ==========================================================
# STAR IMAGE MAP
# ==========================================================

STAR_IMAGES = {
    "Basic": os.path.join(BASE_DIR, "Star_Basic.png"),
    "Average": os.path.join(BASE_DIR, "Star_Average.png"),
    "Good": os.path.join(BASE_DIR, "Star_Good.png"),
    "Outstanding": os.path.join(BASE_DIR, "Star_Outstanding.png"),
}

# ==========================================================
# STAR FUNCTION
# ==========================================================

def draw_rating_stars(rating, x, y, target_height=50):
    rating = str(rating).strip()

    if rating in STAR_IMAGES:
        image_path = STAR_IMAGES[rating]
        img = ImageReader(image_path)
        ow, oh = img.getSize()

        aspect = ow / oh
        target_width = target_height * aspect

        c.drawImage(
            image_path,
            x,
            y,
            width=target_width,
            height=target_height,
            mask="auto"
        )

def draw_bmi_stars(bmi_range, x, y, target_height=35, gap=5):
    """
    Draw 1, 2 or 3 stars based on BMI category
    """

    bmi_range = str(bmi_range).strip().lower()

    # Decide star count
    if bmi_range == "underweight":
        star_count = 1
    elif bmi_range == "overweight":
        star_count = 2
    elif bmi_range == "healthy":
        star_count = 3
    else:
        star_count = 0

    if star_count == 0:
        return

    image_path = os.path.join(BASE_DIR, "Star_BMI.png")
    img = ImageReader(image_path)
    ow, oh = img.getSize()

    aspect = ow / oh
    target_width = target_height * aspect

    for i in range(star_count):
        c.drawImage(
            image_path,
            x + i * (target_width + gap),
            y,
            width=target_width,
            height=target_height,
            mask="auto"
        )

# ==========================================================
# GRID FUNCTION
# ==========================================================

def draw_grid():
    if not SHOW_GRID:
        return
    c.setFont("Helvetica", 6)
    for x in range(0, int(width), 50):
        c.drawString(x, height - 20, str(x))
        c.line(x, 0, x, height)
    for y in range(0, int(height), 50):
        c.drawString(0, y, str(y))
        c.line(0, y, width, y)

# ==========================================================
# INTERPRETATION FUNCTION (SHIFTED RIGHT)
# ==========================================================

def draw_interpretation(text, x, y,
                        font_name="Montserrat-Regular",
                        font_size=9.5,
                        line_height=12,
                        max_width=135,
                        max_lines=4):

    c.setFont(font_name, font_size)
    text = str(text)

    parts = text.split(";")
    current_y = y
    line_count = 0

    for part in parts:
        part = part.strip()
        words = part.split()
        current_line = ""

        for word in words:
            test_line = current_line + " " + word if current_line else word
            text_width = pdfmetrics.stringWidth(test_line, font_name, font_size)

            if text_width <= max_width:
                current_line = test_line
            else:
                if line_count < max_lines:
                    c.drawString(x, current_y, current_line)
                    current_y -= line_height
                    line_count += 1
                current_line = word

        if current_line and line_count < max_lines:
            c.drawString(x, current_y, current_line)
            current_y -= line_height
            line_count += 1

# ==========================================================
# PARAGRAPH FUNCTION (PAGE 6)
# ==========================================================

def draw_paragraph(text, x, y, box_width,
                   font_name="Montserrat-Regular",
                   font_size=10.5,
                   line_height=15):

    c.setFont(font_name, font_size)

    words = str(text).split()
    lines = []
    current_line = ""

    for word in words:
        test_line = current_line + " " + word if current_line else word
        text_width = pdfmetrics.stringWidth(test_line, font_name, font_size)

        if text_width <= box_width:
            current_line = test_line
        else:
            lines.append(current_line)
            current_line = word

    if current_line:
        lines.append(current_line)

    for i, line in enumerate(lines):
        c.drawString(x, y - (i * line_height), line)

    return len(lines) * line_height

def generate_report_for_student(student, output=None, base_output_name=None):
    """
    Generate a PDF report for a single student.

    If ``output`` is None, a PDF file will be created on disk using
    ``base_output_name`` (or ``BASE_OUTPUT_NAME`` by default) plus the
    student's sanitized name. If ``output`` is a filename or a file-like
    object (e.g. BytesIO), the PDF will be written there instead.

    Returns the PDF filename (without any leading directories stripped).
    """
    global c

    student_name_safe = sanitize_filename(student.get("Name", "student"))

    if base_output_name is None:
        base_output_name = BASE_OUTPUT_NAME

    filename = f"{base_output_name}_{student_name_safe}.pdf"
    output_target = output if output is not None else filename

    c = canvas.Canvas(output_target, pagesize=A4)

    # ==========================================================
    # PAGES 1–4
    # ==========================================================

    c.drawImage(os.path.join(BASE_DIR, "1.jpg"), 0, 0, width=width, height=height)

    c.setFont("Montserrat-Bold", 16)
    c.setFillColorRGB(0.05, 0.18, 0.32)
    c.drawString(250, 180, str(student["Name"]))

    c.setFont("Montserrat-Regular", 12)
    c.setFillColorRGB(0.2, 0.2, 0.2)
    c.drawString(220, 155, str(student["School Name"]))
    c.drawString(220, 132, str(int(student["Roll No."])))
    c.drawString(400, 132, str(student["Class & Div."]))

    draw_grid()
    c.showPage()

    for page in ["2.jpg", "3.jpg", "4.jpg"]:
        c.drawImage(os.path.join(BASE_DIR, page), 0, 0, width=width, height=height)
        draw_grid()
        c.showPage()

    # ==========================================================
    # PAGE 5
    # ==========================================================

    c.drawImage(os.path.join(BASE_DIR, "5.jpg"), 0, 0, width=width, height=height)

    c.setFont("Montserrat-SemiBold", 12)
    c.setFillColorRGB(0.07, 0.36, 0.34)
    c.drawString(300, 635, f"{int(student['Height'])} cm / {int(student['Weight'])} kg")

    c.setFont("Montserrat-Regular", 11)
    c.setFillColorRGB(0.2, 0.2, 0.2)
    c.drawString(450, 635, str(student["BMI Range"]))
    # 🔹 BMI Stars (1–3)
    draw_bmi_stars(student["BMI Range"], 70, 630)

    def draw_test_block(score_y, star_y, score_value, star_range, interpretation_text):
        draw_rating_stars(star_range, 70, star_y)

        rating_color = RATING_COLORS.get(str(star_range).strip(), colors.black)

        c.setFont("Montserrat-SemiBold", 14)
        c.setFillColor(rating_color)
        c.drawString(310, score_y, str(score_value))

        c.setFillColorRGB(0.2, 0.2, 0.2)
        draw_interpretation(interpretation_text, 450, score_y - 2)  # SHIFTED RIGHT

    draw_test_block(
        550,
        505,
        f"{student['Seat & Reach']} cm",
        student["Seat & ReachRange"],
        student.get("S&R interpretation", ""),
    )

    draw_test_block(
        460,
        425,
        f"{student['30m Run']} sec",
        student["30m Run Range"],
        student.get("30m interpretation", ""),
    )

    draw_test_block(
        370,
        335,
        f"{student['Ball Throw']} m",
        student["Ball Throw Range"],
        student.get("Ball Throw interpretation", ""),
    )

    draw_test_block(
        290,
        255,
        f"{student['4 X 10m Shutle Run']} sec",
        student["Shuttle Run Range"],
        student.get("Shuttle Run interpretation", ""),
    )

    draw_test_block(
        200,
        165,
        f"{student['S.B.J.']} m",
        student["S.B.J. Range"],
        student.get("S.B.J. interpretation", ""),
    )

    draw_grid()
    c.showPage()

    # ==========================================================
    # PAGE 6 — TABLE + DEVELOPMENT
    # ==========================================================

    c.drawImage(os.path.join(BASE_DIR, "6.jpg"), 0, 0, width=width, height=height)

    c.setFont("Montserrat-Regular", 12)

    tests = [
        (610, "30m Run Range", "30m Run"),
        (575, "S.B.J. Range", "S.B.J."),
        (545, "Ball Throw Range", "Ball Throw"),
        (515, "Shuttle Run Range", "4 X 10m Shutle Run"),
        (485, "Seat & ReachRange", "Seat & Reach"),
    ]

    for y, range_col, value_col in tests:
        rating = str(student[range_col]).strip()
        rating_color = RATING_COLORS.get(rating, colors.black)

        c.setFillColor(rating_color)
        c.drawString(175, y, rating)
        c.drawString(300, y, str(student[value_col]))

    overall_rating = str(student["Overall Grade"]).strip()
    overall_color = RATING_COLORS.get(overall_rating, colors.black)

    c.setFont("Montserrat-SemiBold", 14)
    c.setFillColor(overall_color)
    c.drawString(175, 450, str(student["Output outoff 1000"]))
    c.drawString(300, 450, str(student["Overall Grade"]))

    box_width = 420
    start_y = 330

    c.setFillColorRGB(0.1, 0.1, 0.1)  # Reset to standard black

    used_height = draw_paragraph(student["Rerecommendetion"], 90, start_y, box_width)
    start_y -= used_height + 20

    strong_text = student["Strong And Weak Points"]

    if "Weak Factor:" in strong_text:
        strong_part, weak_part = strong_text.split("Weak Factor:", 1)
        strong_part = strong_part.strip()
        weak_part = "Weak Factor: " + weak_part.strip()
    else:
        strong_part = strong_text
        weak_part = ""

    c.setFillColorRGB(0.0, 0.6, 0.3)
    used_height = draw_paragraph(
        strong_part,
        90,
        start_y,
        box_width,
        font_name="Montserrat-SemiBold",
    )
    start_y -= used_height + 10

    if weak_part:
        c.setFillColorRGB(0.85, 0.1, 0.1)
        used_height = draw_paragraph(
            weak_part,
            90,
            start_y,
            box_width,
            font_name="Montserrat-SemiBold",
        )
        start_y -= used_height + 20

    c.setFillColorRGB(0.1, 0.1, 0.1)
    draw_paragraph(student["Final Recommendation"], 90, start_y, box_width)

    draw_grid()
    c.showPage()

    # ==========================================================
    # PAGE 7
    # ==========================================================

    c.drawImage(os.path.join(BASE_DIR, "7.jpg"), 0, 0, width=width, height=height)
    draw_grid()

    c.save()
    print(f"✅ Report generated for {student['Name']}: {os.path.basename(filename)}")

    return os.path.basename(filename)


def generate_reports_zip_from_df(df, base_output_name=None):
    """
    Generate a ZIP archive (as bytes) containing one PDF per student.
    """
    if base_output_name is None:
        base_output_name = BASE_OUTPUT_NAME

    zip_buffer = io.BytesIO()

    with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        for _, student in df.iterrows():
            pdf_buffer = io.BytesIO()
            filename = generate_report_for_student(
                student, output=pdf_buffer, base_output_name=base_output_name
            )
            pdf_buffer.seek(0)
            zf.writestr(os.path.basename(filename), pdf_buffer.read())

    zip_buffer.seek(0)
    return zip_buffer.getvalue()


if __name__ == "__main__":
    df = pd.read_excel(EXCEL_PATH)
    df.columns = df.columns.str.strip()

    reports_dir = os.path.join(BASE_DIR, "reports")
    os.makedirs(reports_dir, exist_ok=True)

    # Generate individual PDFs into a dedicated folder
    local_base = os.path.join(reports_dir, BASE_OUTPUT_NAME)

    for _, student in df.iterrows():
        generate_report_for_student(student, base_output_name=local_base)

    # Also generate a ZIP containing all reports for convenience
    zip_bytes = generate_reports_zip_from_df(df)
    zip_path = os.path.join(BASE_DIR, "reports.zip")
    with open(zip_path, "wb") as f:
        f.write(zip_bytes)

    print(
        f"✅ Sports Spark Final Reports Generated Successfully for {len(df)} students "
        f"in '{reports_dir}' and zipped to '{zip_path}'"
    )