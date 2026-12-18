import io
import re
import shutil
import subprocess
import sys
import time
from difflib import SequenceMatcher
from pathlib import Path

import pdfplumber
import pytest
from fpdf import FPDF
from PIL import Image

from app import extraction, ocr
from app.extraction import UnreadableResume, extract_resume, extract_text
from app.format_checks import check_format

FIXTURES = Path(__file__).resolve().parents[2] / "test-resumes" / "comparison"
has_tesseract = pytest.mark.skipif(shutil.which("tesseract") is None, reason="Install Tesseract for OCR integration checks")


@has_tesseract
def test_real_scan_recovers_at_least_95_percent_of_known_words_and_keeps_image_warning():
    path = FIXTURES / "scanned-resume.pdf"
    with pdfplumber.open(path) as pdf:
        assert all(not page.extract_text() for page in pdf.pages)
    started = time.monotonic()
    extracted = extract_resume(path, "pdf")
    assert extracted.used_ocr
    assert time.monotonic() - started < 20
    words = lambda text: re.findall(r"\w+", text.lower())
    expected = words((FIXTURES / "scanned-resume.txt").read_text())
    actual = words(extracted.text)
    recognized = sum(block.size for block in SequenceMatcher(None, expected, actual).get_matching_blocks())
    assert recognized / max(len(expected), len(actual)) >= 0.95
    assert "Python" in extracted.text and "SQL" in extracted.text
    assert "images" in {problem.code for problem in check_format(path, "pdf", extracted.text)}


def test_text_pdf_fast_path_does_not_invoke_ocr(monkeypatch):
    def unexpected(_):
        raise AssertionError("OCR must not run for a readable text PDF")
    monkeypatch.setattr(extraction, "read_scanned_pdf", unexpected)
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", size=12)
    pdf.cell(0, 10, "Python and SQL")
    extracted = extract_resume(bytes(pdf.output()), "pdf")
    assert extracted.text == "Python and SQL"
    assert not extracted.used_ocr


def test_missing_engine_preserves_the_clear_scan_error(monkeypatch):
    monkeypatch.setattr(ocr.shutil, "which", lambda _: None)
    with pytest.raises(UnreadableResume, match="probably a scanned image"):
        extract_text(FIXTURES / "scanned-resume.pdf", "pdf")


def test_ocr_can_be_disabled(monkeypatch):
    monkeypatch.setenv("HIRELENS_OCR_ENABLED", "false")
    with pytest.raises(UnreadableResume, match="probably a scanned image"):
        extract_text(FIXTURES / "scanned-resume.pdf", "pdf")


@has_tesseract
def test_scan_page_limit_rejects_instead_of_truncating():
    image = Image.new("RGB", (100, 100), "white")
    output = io.BytesIO()
    image.save(output, "PDF", save_all=True, append_images=[image] * 5)
    with pytest.raises(UnreadableResume, match="at most five"):
        extract_text(output.getvalue(), "pdf")


@has_tesseract
def test_scan_pixel_limit_is_checked_before_rendering():
    pdf = FPDF(format=(1000, 1000))
    pdf.add_page()
    with pytest.raises(UnreadableResume, match="too large"):
        extract_text(bytes(pdf.output()), "pdf")


def test_timeout_kills_the_worker_and_returns_a_clear_error(monkeypatch):
    real_popen = subprocess.Popen
    workers = []
    def slow_worker(_args, **kwargs):
        worker = real_popen([sys.executable, "-c", "import time; time.sleep(60)"], **kwargs)
        workers.append(worker)
        return worker
    monkeypatch.setattr(ocr.shutil, "which", lambda _: sys.executable)
    monkeypatch.setattr(ocr.subprocess, "Popen", slow_worker)
    monkeypatch.setattr(ocr, "OCR_TIMEOUT_SECONDS", 0.1)
    with pytest.raises(ocr.OcrError, match="took too long"):
        ocr.read_scanned_pdf(b"synthetic input")
    assert workers[0].poll() is not None


@has_tesseract
def test_scanned_resume_analysis_reports_ocr_and_is_persisted(client, jobs):
    path = FIXTURES / "scanned-resume.pdf"
    uploaded = client.post("/api/resumes", files={"file": (path.name, path.read_bytes())}).json()
    started = client.post(f"/api/resumes/{uploaded['id']}/analysis", json={"job_description": "C, R and Python"})
    assert started.status_code == 202
    job = jobs.wait(started.json()["id"], timeout=30)
    assert job.status == "done"
    result = client.get(f"/api/analyses/{job.id}").json()["result"]
    assert result["used_ocr"] is True
    assert result["keyword_match"]["percentage"] == 100
    assert result["sections"]["missing"] == []
    assert any(d["code"] == "images" for d in result["ats_score"]["deductions"])
