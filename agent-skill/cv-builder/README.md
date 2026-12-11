# cv-builder — free agent skill

Build ATS-friendly CVs and check how ATS-friendly an existing CV is, straight from your
AI agent (Claude Code, Codex, Cursor and other agents that support `SKILL.md`).

- Create a CV from a conversation: HTML + PDF, 7 color themes, English or Turkish headings
- Score any PDF / DOCX / TXT CV for ATS compatibility (0-100) with concrete fixes
- Compare a CV against a job posting and see which keywords are missing
- Detects image-based (scanned) PDFs that ATS systems cannot read

Free and open source (MIT). Based on the [cv-builder](https://github.com/dead1yghost/cv-builder) web app.

## Install

Copy the `cv-builder` folder into your agent's skills folder, for example for Claude Code:

```bash
cp -r cv-builder ~/.claude/skills/
```

Requirements: Python 3.9+, `pip install pypdf` for reading PDFs, and Playwright or
Chrome/Chromium for PDF export (without them you get HTML to print as PDF).

## Use

Just ask your agent:

- "Make me an ATS-friendly CV" / "Bana ATS uyumlu bir CV hazırla"
- "What's the ATS score of cv.pdf?"
- "How well does my CV match this job posting?"

Or run the scripts yourself:

```bash
python3 scripts/render_cv.py assets/example-cv.json --theme blue --pdf cv.pdf
python3 scripts/ats_score.py cv.pdf --job job.txt
```
