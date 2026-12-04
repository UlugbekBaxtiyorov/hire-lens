# Changelog

All notable changes to HireLens are documented in this file.

## [1.0.3] - 2026-12-04

Student 4 contribution: privacy, background analysis, documentation, and known limitations ([#82](https://github.com/UlugbekBaxtiyorov/hire-lens/pull/82)).

### Added

- A privacy notice and consent checkbox before uploading, and encrypted storage.
- Cookie-based sessions, CSRF protection, password hashing, and login rate limits.
- A background analysis API with progress tracking and timeout handling.
- Local development commands, a user guide, a demo script, sample resumes, and automated backend and frontend checks.

### Known limitations

- Automatic resume deletion after 24 hours (DP-29) is not implemented in this release.
- Scanned resumes without a readable text layer are not supported.
- Hiring-chance results are estimates, not guarantees of an employment outcome.
- Demo deployment requires hosting configuration; the deployment workflow is disabled until configured.

## [1.0.2] - 2026-12-04

Student 3 contribution: accounts, sign-in, and application pages ([#81](https://github.com/UlugbekBaxtiyorov/hire-lens/pull/81)).

### Added

- Email and password accounts, candidate profiles, and account-linked history across devices.
- Optional Google sign-in when OAuth credentials are configured.
- Home, Check, History, Profile, and Login pages using the HireLens dark theme.

## [1.0.1] - 2026-12-04

Student 2 contribution: analysis feedback, reports, and history ([#80](https://github.com/UlugbekBaxtiyorov/hire-lens/pull/80)).

### Added

- An explainable hiring-chance estimate and improvement suggestions ranked by their estimated impact.
- Downloadable PDF analysis reports.
- Previous analysis results and comparisons between resume revisions, with an option to clear history.

## [1.0.0] - 2026-12-04

Initial release of HireLens, a resume analyzer for job candidates.

Student 1 contribution: core resume analysis ([#78](https://github.com/UlugbekBaxtiyorov/hire-lens/pull/78)).

### Added

- PDF and DOCX resume uploads up to 5 MB, with drag-and-drop support, upload progress, and file validation.
- Resume text extraction and detection of contact, summary, experience, education, and skills sections.
- ATS formatting checks and a score from 0 to 100, with explanations of deductions and suggested fixes.
- Job-description keyword matching with matched and missing keywords.

[1.0.3]: https://github.com/UlugbekBaxtiyorov/hire-lens/releases/tag/v1.0.3
[1.0.2]: https://github.com/UlugbekBaxtiyorov/hire-lens/releases/tag/v1.0.2
[1.0.1]: https://github.com/UlugbekBaxtiyorov/hire-lens/releases/tag/v1.0.1
[1.0.0]: https://github.com/UlugbekBaxtiyorov/hire-lens/releases/tag/v1.0.0
