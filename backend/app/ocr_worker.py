"""Short-lived OCR worker. Input PDF and output text travel through pipes."""

import io
import math
import subprocess
import sys

import pdfplumber

from app.ocr import OCR_MAX_PAGES, OCR_MAX_PIXELS, OCR_RESOLUTION


def recognize(data: bytes, executable: str) -> str:
    with pdfplumber.open(io.BytesIO(data)) as pdf:
        if len(pdf.pages) > OCR_MAX_PAGES:
            raise ValueError("page limit")
        texts = []
        for page in pdf.pages:
            pixels = math.ceil(page.width * OCR_RESOLUTION / 72) * math.ceil(page.height * OCR_RESOLUTION / 72)
            if pixels > OCR_MAX_PIXELS:
                raise ValueError("pixel limit")
            image = page.to_image(resolution=OCR_RESOLUTION, antialias=True).original
            try:
                buffer = io.BytesIO()
                image.save(buffer, format="PNG")
                result = subprocess.run(
                    [executable, "stdin", "stdout", "-l", "eng", "--psm", "3"],
                    input=buffer.getvalue(), stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                    check=True,
                )
                texts.append(result.stdout.decode("utf-8").strip())
            finally:
                image.close()
        return "\n\n".join(texts)


def main() -> int:
    try:
        text = recognize(sys.stdin.buffer.read(), sys.argv[1])
    except ValueError:
        return 2
    except Exception:
        return 3
    sys.stdout.buffer.write(text.encode("utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
