#!/usr/bin/env python3
"""Render a CV from JSON to ATS-friendly HTML, and optionally to PDF.

Usage:
  render_cv.py cv.json [--theme teal] [--lang en|tr] [--layout single|two-col]
               [--out cv.html] [--pdf cv.pdf]
"""
import argparse
import html
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

THEMES = {
    "teal":   ("#2B7A78", "#17252A"),
    "blue":   ("#2563EB", "#1E3A8A"),
    "green":  ("#059669", "#064E3B"),
    "purple": ("#7C3AED", "#4C1D95"),
    "red":    ("#DC2626", "#7F1D1D"),
    "orange": ("#EA580C", "#7C2D12"),
    "gray":   ("#4B5563", "#1F2937"),
}

LABELS = {
    "en": {"summary": "Summary", "experience": "Experience", "projects": "Projects",
           "education": "Education", "skills": "Skills", "languages": "Languages",
           "certifications": "Certifications", "interests": "Interests",
           "personal": "Personal Information", "present": "Present",
           "birth_year": "Birth year", "nationality": "Nationality",
           "military_status": "Military status", "driving_license": "Driving license",
           "general": "General"},
    "tr": {"summary": "Özet", "experience": "Deneyim", "projects": "Projeler",
           "education": "Eğitim", "skills": "Beceriler", "languages": "Diller",
           "certifications": "Sertifikalar", "interests": "İlgi Alanları",
           "personal": "Kişisel Bilgiler", "present": "Devam ediyor",
           "birth_year": "Doğum yılı", "nationality": "Uyruk",
           "military_status": "Askerlik durumu", "driving_license": "Ehliyet",
           "general": "Genel"},
}


def e(value):
    return html.escape(str(value or ""), quote=True)


def date_range(item, L):
    start = item.get("start_date") or ""
    end = L["present"] if item.get("is_current") else (item.get("end_date") or "")
    if start and end:
        return f"{e(start)} – {e(end)}"
    return e(start or end)


def bullets_of(item):
    if item.get("bullets"):
        return [b for b in item["bullets"] if str(b).strip()]
    desc = item.get("description") or ""
    return [line.strip().lstrip("•-* ").strip() for line in desc.splitlines() if line.strip()]


def section(title, body):
    return f'<section><h2>{e(title)}</h2>{body}</section>' if body else ""


def build_html(cv, theme="teal", lang="en", layout="single"):
    primary, secondary = THEMES[theme]
    L = LABELS[lang]
    p = cv.get("personal") or {}
    if not p.get("full_name"):
        raise ValueError("personal.full_name is required")

    contact = [p.get(k) for k in ("email", "phone", "city", "linkedin", "github", "website")]
    contact_html = " | ".join(e(c) for c in contact if c)

    photo = ""
    if p.get("photo"):
        src = p["photo"]
        if not src.startswith(("http://", "https://", "data:")):
            src = Path(src).resolve().as_uri()
        photo = f'<img class="photo" src="{e(src)}" alt="">'

    summary = f'<p>{e(p["summary"])}</p>' if p.get("summary") else ""

    exp = ""
    for x in cv.get("experience") or []:
        meta = " | ".join(v for v in (date_range(x, L), e(x.get("location"))) if v)
        items = "".join(f"<li>• {e(b)}</li>" for b in bullets_of(x))
        exp += (f'<div class="entry"><div class="row"><span class="entry-title">{e(x.get("job_title"))}</span>'
                f'<span class="date">{meta}</span></div>'
                f'<div class="sub">{e(x.get("company"))}</div>'
                f'{"<ul>" + items + "</ul>" if items else ""}</div>')

    proj = ""
    for x in cv.get("projects") or []:
        sub = " | ".join(e(v) for v in (x.get("technologies"), x.get("url")) if v)
        sub_html = f'<div class="sub">{sub}</div>' if sub else ""
        desc = x.get("description")
        desc_html = "<p>" + e(desc) + "</p>" if desc else ""
        proj += (f'<div class="entry"><div class="entry-title">{e(x.get("name"))}</div>'
                 f'{sub_html}{desc_html}</div>')

    edu = ""
    for x in cv.get("education") or []:
        degree = " ".join(v for v in (x.get("degree"), x.get("field_of_study")) if v)
        if x.get("grade"):
            degree += f" ({x['grade']})"
        edu += (f'<div class="entry"><div class="row"><span class="entry-title">{e(x.get("school"))}</span>'
                f'<span class="date">{date_range(x, L)}</span></div>'
                + (f'<div class="sub">{e(degree)}</div>' if degree else "") + '</div>')

    skills = ""
    for g in cv.get("skills") or []:
        items = g.get("items") or []
        if items:
            skills += f'<p><strong>{e(g.get("category") or L["general"])}:</strong> {e(", ".join(items))}</p>'

    langs = ""
    for x in cv.get("languages") or []:
        level = " – " + e(x.get("level")) if x.get("level") else ""
        langs += f'<p><strong>{e(x.get("name"))}</strong>{level}</p>'

    certs = ""
    for x in cv.get("certifications") or []:
        extra = ", ".join(v for v in (x.get("issuer"), x.get("date")) if v)
        certs += f'<p><strong>{e(x.get("name"))}</strong>' + (" – " + e(extra) if extra else "") + "</p>"

    interests = f'<p>{e(", ".join(cv.get("interests") or []))}</p>' if cv.get("interests") else ""

    personal = "".join(
        f'<p><strong>{L[k]}:</strong> {e(p[k])}</p>'
        for k in ("birth_year", "nationality", "military_status", "driving_license") if p.get(k))

    main = (section(L["summary"], summary) + section(L["experience"], exp) +
            section(L["projects"], proj) + section(L["education"], edu))
    side = (section(L["skills"], skills) + section(L["languages"], langs) +
            section(L["certifications"], certs) + section(L["interests"], interests) +
            section(L["personal"], personal))

    if layout == "two-col":
        body = f'<div class="cols"><div class="main">{main}</div><div class="side">{side}</div></div>'
    else:
        # Single column reads in the right order in every ATS parser.
        body = (section(L["summary"], summary) + section(L["experience"], exp) +
                section(L["skills"], skills) + section(L["projects"], proj) +
                section(L["education"], edu) + section(L["languages"], langs) +
                section(L["certifications"], certs) + section(L["interests"], interests) +
                section(L["personal"], personal))

    title_html = '<div class="title">' + e(p.get("title")) + '</div>' if p.get("title") else ""
    contact_div = '<div class="contact">' + contact_html + '</div>' if contact_html else ""
    name = e(p["full_name"])
    return f"""<!DOCTYPE html>
<html lang="{lang}">
<head>
<meta charset="UTF-8">
<title>{name} - CV</title>
<style>
@page {{ size: A4; margin: 12mm 15mm; }}
* {{ margin: 0; padding: 0; box-sizing: border-box; }}
body {{ font-family: Arial, Helvetica, sans-serif; font-size: 10pt; line-height: 1.4; color: #333; }}
.page {{ max-width: 800px; margin: 0 auto; padding: 20px; }}
header {{ border-bottom: 2px solid {primary}; padding-bottom: 12px; margin-bottom: 16px; overflow: hidden; }}
.name {{ font-size: 22pt; font-weight: bold; color: {secondary}; text-transform: uppercase; }}
.title {{ font-size: 11pt; color: {primary}; margin: 4px 0; }}
.contact {{ font-size: 9pt; color: #555; }}
.photo {{ width: 95px; height: 95px; border-radius: 50%; object-fit: cover; float: right; margin-left: 16px; }}
section {{ margin-bottom: 14px; }}
h2 {{ font-size: 11.5pt; color: {secondary}; text-transform: uppercase; border-bottom: 1.5px solid {primary};
      padding-bottom: 2px; margin-bottom: 8px; }}
.entry {{ margin-bottom: 10px; page-break-inside: avoid; }}
.row {{ display: flex; justify-content: space-between; gap: 12px; }}
.entry-title {{ font-weight: bold; }}
.sub {{ color: {primary}; font-weight: bold; font-size: 9pt; }}
.date {{ color: #777; font-size: 8.5pt; white-space: nowrap; }}
ul {{ margin: 4px 0 0 4px; list-style: none; }}  /* bullet is real text, so ATS sees it */
li, section p {{ font-size: 9.5pt; color: #444; margin-bottom: 2px; }}
.cols {{ display: flex; gap: 28px; }} .main {{ flex: 2; }} .side {{ flex: 1; min-width: 180px; }}
</style>
</head>
<body><div class="page">
<header>{photo}
<div class="name">{name}</div>
{title_html}
{contact_div}
</header>
{body}
</div></body></html>
"""


def html_to_pdf(html_path, pdf_path):
    html_path, pdf_path = Path(html_path).resolve(), Path(pdf_path).resolve()
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page()
            page.goto(html_path.as_uri())
            page.pdf(path=str(pdf_path), format="A4", print_background=True, prefer_css_page_size=True)
            browser.close()
        return True
    except Exception:
        pass
    for name in ("chromium", "chromium-browser", "google-chrome", "google-chrome-stable", "chrome", "msedge"):
        exe = shutil.which(name)
        if exe:
            r = subprocess.run([exe, "--headless", "--no-sandbox", "--disable-gpu", "--no-pdf-header-footer",
                                f"--print-to-pdf={pdf_path}", html_path.as_uri()],
                               capture_output=True, timeout=120)
            if r.returncode == 0 and pdf_path.exists():
                return True
    return False


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("json_file")
    ap.add_argument("--theme", default="teal", choices=sorted(THEMES))
    ap.add_argument("--lang", default="en", choices=sorted(LABELS))
    ap.add_argument("--layout", default="single", choices=["single", "two-col"])
    ap.add_argument("--out", help="HTML output path (default: next to the JSON)")
    ap.add_argument("--pdf", help="also write a PDF here")
    args = ap.parse_args()

    cv = json.loads(Path(args.json_file).read_text(encoding="utf-8"))
    try:
        doc = build_html(cv, args.theme, args.lang, args.layout)
    except ValueError as err:
        sys.exit(f"error: {err}")

    out = Path(args.out) if args.out else Path(args.json_file).with_suffix(".html")
    out.write_text(doc, encoding="utf-8")
    print(f"HTML written: {out}")

    if args.pdf:
        if html_to_pdf(out, args.pdf):
            print(f"PDF written: {args.pdf}")
        else:
            print("PDF not written: no Playwright or Chrome/Chromium found. "
                  f"Open {out} in a browser and use Print > Save as PDF.", file=sys.stderr)
            sys.exit(2)


if __name__ == "__main__":
    main()
