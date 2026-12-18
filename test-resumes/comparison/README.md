# Comparison fixtures

All names and contact details are synthetic.

- `inline-skills-and-c.docx`: use job description `C, R and Python`. Original main misses the skills heading and reports 100% keyword coverage; the fixed app finds Skills, reports 67%, and lists R as missing.
- `scanned-resume.pdf`: a real image-only rendering of the text in `scanned-resume.txt`. The original app rejects it; the fixed app recovers the text locally and retains the image-format warning.
- After analysis in the fixed app, refresh the same tab. The saved results should return without uploading again.

Regenerate with `python -m scripts.generate_comparison_resumes` from `backend/`.
