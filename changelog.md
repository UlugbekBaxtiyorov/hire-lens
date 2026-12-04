# Changelog

All notable changes to HireLens are documented in this file.

## [1.0.0] - 2026-12-04

Initial release of HireLens, a resume analyzer for job candidates.

### Added

- PDF and DOCX resume uploads up to 5 MB, with drag-and-drop support, upload progress, and file validation.
- Resume text extraction and detection of contact, summary, experience, education, and skills sections.
- ATS formatting checks and a score from 0 to 100, with explanations of deductions and suggested fixes.
- Job-description keyword matching with matched and missing keywords.
- An explainable hiring-chance estimate and improvement suggestions ranked by their estimated impact.
- Downloadable PDF analysis reports.
- Previous analysis results and comparisons between resume revisions, with an option to clear history.
- Email and password accounts, candidate profiles, and account-linked history across devices.
- Optional Google sign-in when OAuth credentials are configured.
- A privacy notice and consent checkbox before uploading, and encrypted storage.
- Cookie-based sessions, CSRF protection, password hashing, and login rate limits.
- A background analysis API with progress tracking and timeout handling.
- Home, Check, History, Profile, and Login pages using the HireLens dark theme.
- Local development commands, a user guide, a demo script, sample resumes, and automated backend and frontend checks.

### Known limitations

- Automatic resume deletion after 24 hours (DP-29) is not implemented in this release.
- Scanned resumes without a readable text layer are not supported.
- Hiring-chance results are estimates, not guarantees of an employment outcome.
- Demo deployment requires hosting configuration; the deployment workflow is disabled until configured.

[1.0.0]: https://github.com/UlugbekBaxtiyorov/hire-lens/releases/tag/v1.0.0
