"""Synthetic documents for comparing the four fixes with main."""

import io
from pathlib import Path

import pdfplumber
from docx import Document
from fpdf import FPDF

ROOT = Path(__file__).resolve().parents[2] / "test-resumes" / "comparison"
SCAN_LINES = [
    "Alex Example", "alex@example.com", "+1 202 555 0142",
    "Summary", "Software developer building reliable tools with Python and SQL.",
    "Experience", "Example Company, Software Developer, 2021 to 2025",
    "Built reporting tools with Python and SQL. Reduced processing time by 30 percent.",
    "Education", "Bachelor of Science in Computer Science, 2020",
    "Skills", "Python, SQL, C, R, Git, Docker",
]


def main():
    ROOT.mkdir(parents=True, exist_ok=True)
    document = Document()
    for line in [
        "Alex Example", "alex@example.com", "+1 202 555 0142",
        "Summary", "Software developer building reliable tools.",
        "Experience", "Example Company, Software Developer, 2021 to 2025",
        "Built reporting tools with Python.",
        "Education", "BSc Computer Science, 2020", "Skills — C, Python",
    ]:
        document.add_paragraph(line)
    document.save(ROOT / "inline-skills-and-c.docx")
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", size=14)
    for line in SCAN_LINES:
        pdf.cell(0, 10, line, new_x="LMARGIN", new_y="NEXT")
    with pdfplumber.open(io.BytesIO(bytes(pdf.output()))) as parsed:
        image = parsed.pages[0].to_image(resolution=150, antialias=True).original
        image.save(ROOT / "scanned-resume.pdf", "PDF", resolution=150)
        image.close()
    (ROOT / "scanned-resume.txt").write_text("\n".join(SCAN_LINES) + "\n")
    (ROOT / "README.md").write_text("""# Comparison fixtures

All names and contact details are synthetic.

- `inline-skills-and-c.docx`: use job description `C, R and Python`. Original main misses the skills heading and reports 100% keyword coverage; the fixed app finds Skills, reports 67%, and lists R as missing.
- `scanned-resume.pdf`: a real image-only rendering of the text in `scanned-resume.txt`. The original app rejects it; the fixed app recovers the text locally and retains the image-format warning.
- After analysis in the fixed app, refresh the same tab. The saved results should return without uploading again.

Regenerate with `python -m scripts.generate_comparison_resumes` from `backend/`.
""")


if __name__ == "__main__":
    main()
