# Document design and export

Use a single-column readable document with contact/name in body, headings, normal paragraphs and real list bullets, consistent typography and margins (generally 0.6–0.85 in), restrained accessible accent color. Four themes: Classic ATS (charcoal), Modern Professional (teal-blue), Executive (navy), Technology (deep teal). Use page count appropriate to career and target employer, not an arbitrary universal limit. Keep headings attached to next content; do not force content into tiny text. Match country/language conventions and explicit application instructions.

Use host document generation and render/inspection guidance when available, especially for Arabic/RTL, CJK and complex scripts. For an offline fallback, prepare approved resume JSON matching assets/resume-template.json and run:
  python3 scripts/build_resume.py approved.json --format docx --theme modern --output resume.docx
  python3 scripts/build_resume.py approved.json --format pdf --theme modern --output resume.pdf
The bundled fallback requires optional host-installed python-docx (DOCX) or ReportLab and a suitable Latin font (PDF). It does not install packages or use the network. For unsupported PDF scripts, use an available shaping-aware renderer and verify extraction/appearance; otherwise deliver DOCX or text and disclose limitation. Do not require user setup unless requested. Use separate files for alternate designs; never claim old and new formats are identically parseable.

Run scripts/ats_check.py on saved files, compare extracted content to approved JSON, check actual pages and reading order using rendering where available. Verify files open, no clipped sections, all content and contact information visible, no hidden text or surplus blank pages. Preserve user-approved text. Report limitations and deliver exact verified files via supported host storage.
