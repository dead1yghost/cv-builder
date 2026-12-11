---
name: cv-builder
description: Build an ATS-friendly CV (resume) as a clean HTML/PDF in one of seven color themes, and score an existing CV (PDF, DOCX or TXT) for ATS compatibility with concrete fixes. Use when the user asks to create, rewrite, tailor, format or export a CV/resume/özgeçmiş, or asks how ATS-friendly their CV is or how well it matches a job posting.
---

# CV Builder

Two jobs, each backed by a script in `scripts/`:

1. **Build** a CV from the user's information → `render_cv.py` (JSON → HTML → PDF)
2. **Score** an existing CV for ATS compatibility → `ats_score.py`

Scripts need Python 3.9+. PDF reading uses `pypdf` (`pip install pypdf`); PDF export
uses Playwright's Chromium if available, otherwise the HTML is printed to PDF by the user.

## Building a CV

1. Collect the user's information. If they gave you an old CV, run `ats_score.py --dump-text`
   on it to get its text instead of asking them to retype everything. Ask only for what is
   missing; never invent jobs, dates, degrees or numbers.
2. Write the data as JSON following `references/cv-schema.md`
   (a full example is in `assets/example-cv.json`).
3. Rewrite descriptions so ATS systems and recruiters read them well:
   - one bullet per achievement, starting with an action verb ("Developed", "Led", "Geliştirdim")
   - quantify where the user gave you numbers; do not make numbers up
   - if a job posting was given, mirror its exact keywords where they are true for the user
4. Render:
   ```bash
   python3 scripts/render_cv.py cv.json --theme teal --out cv.html --pdf cv.pdf
   ```
   Themes: `teal` (default), `blue`, `green`, `purple`, `red`, `orange`, `gray`.
   `--lang tr` switches section headings to Turkish (default `en`).
5. Score the result (next section) and fix anything below 80 before handing it over.

## Scoring a CV

```bash
python3 scripts/ats_score.py path/to/cv.pdf            # PDF, DOCX or TXT
python3 scripts/ats_score.py cv.pdf --job job.txt      # also match against a job posting
python3 scripts/ats_score.py cv.pdf --json             # machine-readable output
```

The score (0-100) is a weighted mix of: contact info (20), standard sections (25),
keywords and action verbs (25), length (15) and formatting (15). With `--job`, a
job-match section lists the posting's frequent words that the CV is missing. That list
is raw word frequency: use your judgment to keep the real skills and requirements and
ignore filler words, and only suggest adding ones that are true for the user.

If the script reports that no text could be extracted, the PDF is image-based (scanned).
Tell the user plainly that real ATS systems cannot read it either, and offer to rebuild it
with `render_cv.py`.

When reporting results: give the score, then the 3-5 most valuable fixes in order. The
score is a heuristic, not what any specific ATS will compute — say so if the user treats
it as a guarantee.

## Rules

- Keep the layout ATS-safe: no tables for layout, no text in images, standard section names.
- A photo is optional (`photo` field); recommend leaving it out for US/UK applications.
- Personal fields like birth year, military status or nationality are common in Turkish CVs
  but should be left out for most other countries; ask if unsure.
