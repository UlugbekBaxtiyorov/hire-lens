"""Optional local OCR, isolated from the API with a hard process deadline."""

import os
import shutil
import signal
import subprocess
import sys
from pathlib import Path

OCR_TIMEOUT_SECONDS = 20
OCR_MAX_PAGES = 5
OCR_MAX_PIXELS = 4_000_000
OCR_RESOLUTION = 150


class OcrError(Exception):
    pass


def read_scanned_pdf(data: bytes) -> str:
    executable = shutil.which("tesseract")
    if os.environ.get("HIRELENS_OCR_ENABLED", "true").lower() == "false" or not executable:
        return ""
    # The worker renders and recognizes in memory. A process group allows a
    # timeout to stop both the PDF renderer and any Tesseract child process.
    process = subprocess.Popen(
        [sys.executable, "-m", "app.ocr_worker", executable],
        cwd=Path(__file__).resolve().parents[1],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        start_new_session=True,
        env={**os.environ, "OMP_THREAD_LIMIT": "1"},
    )
    try:
        output, _ = process.communicate(data, timeout=OCR_TIMEOUT_SECONDS)
    except subprocess.TimeoutExpired:
        if os.name == "posix":
            os.killpg(process.pid, signal.SIGKILL)
        else:
            process.kill()
        process.communicate()
        raise OcrError("Reading this scan took too long. Upload a text-based PDF or DOCX instead.") from None
    if process.returncode == 2:
        raise OcrError("This scan is too large to read automatically. Use at most five standard-size pages, or upload a text-based PDF or DOCX.")
    if process.returncode != 0:
        raise OcrError("We couldn't read this scan. Try a clearer scan, a text-based PDF or a DOCX file.")
    return output.decode("utf-8").strip()
