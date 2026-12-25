# CV Builder Pro Max

An AI-powered career document management skill for creating, updating, tailoring and validating professional, ATS-friendly CVs and resumes.

## What it does

- **Create a new CV:** guided, section-by-section career intake and approval.
- **Update an existing CV:** review PDF, DOCX or text, improve wording and preserve verified facts.
- **ATS compatibility review:** check readability, headings, contact details, text extraction, formatting and other parsing risks; provide an explainable readiness estimate.
- **Job-specific tailoring:** compare a CV with a job description, identify relevant keywords and evidence, and tailor content without inventing experience.
- **Career gap analysis:** distinguish supported requirements, missing evidence and potential development opportunities.
- **Master career profile:** reuse verified experience, skills, education, certifications and achievements with the user's permission.
- **Career documents:** prepare cover letters, LinkedIn headlines and summaries, professional biographies, portfolio content and interview preparation.
- **Professional templates:** choose from Classic ATS, Modern Professional, Executive and Technology single-column designs.
- **Export:** create editable DOCX and searchable PDF files when supported by the host.
- **International and multilingual CVs:** adapt language, layout and regional conventions to the target market.
- **Optional integrations:** recommend relevant available tools, with a clear connect or skip choice and consent before sharing data.

## How to use

On an AI platform supporting skills, add this repository as a skill according to that platform's instructions. Open [SKILL.md](SKILL.md) for the full skill. On prompt-only platforms, use [portable instructions](assets/universal-instructions.txt). The skill is designed to be portable across AI assistants; available capabilities vary by host.

Example prompts:

- “Build an ATS-friendly CV for an IT engineer.”
- “Review my existing CV and identify ATS formatting issues.”
- “Tailor my CV to this job description without adding unverified experience.”
- “Prepare a cover letter and LinkedIn summary using my approved career profile.”

## Privacy and limitations

No mandatory paid integrations. Use verified facts only; no fabricated qualifications, employers, achievements or metrics. Profile storage and external data sharing require user authorization. The ATS readiness estimate is a diagnostic, not an official employer score or a guarantee of interviews. Local document exports require suitable installed dependencies (python-docx, ReportLab and pypdf as applicable); complex-script PDF exports require a compatible shaping-aware renderer. Third-party AI platform and integration behavior depends on the host and has not been independently verified.

## License

[MIT](LICENSE) — Copyright (c) 2026 Haidar Majd Merhej.
