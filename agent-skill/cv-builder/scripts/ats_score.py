#!/usr/bin/env python3
"""Score a CV (PDF, DOCX or TXT) for ATS compatibility.

Usage:
  ats_score.py cv.pdf [--job job.txt] [--json] [--dump-text]

Exit codes: 0 scored, 2 no text could be extracted (image-based PDF), 1 other error.
"""
import argparse
import json
import re
import sys
import zipfile
from pathlib import Path

WEIGHTS = {"contact": 20, "sections": 25, "keywords": 25, "length": 15, "format": 15}

SECTION_KEYWORDS = {
    "experience": ["experience", "employment", "work history", "deneyim", "iş deneyimi", "tecrübe"],
    "education": ["education", "eğitim", "öğrenim"],
    "skills": ["skills", "beceri", "yetenek", "yetkinlik"],
    "summary": ["summary", "profile", "about", "özet", "profil", "hakkımda"],
}

TECH_KEYWORDS = ["php", "java", "python", "javascript", "typescript", "sql", "html", "css", "api",
                 "git", "react", "node", "docker", "linux", "aws", "azure", "excel", "c#", "go"]

ACTION_VERBS = ["developed", "managed", "led", "created", "implemented", "designed", "built",
                "improved", "reduced", "increased", "launched", "delivered", "optimized",
                "geliştirdim", "yönettim", "oluşturdum", "tasarladım", "uyguladım", "liderlik",
                "artırdım", "azalttım", "geliştirdi", "yönetti"]

CITIES = ["istanbul", "ankara", "izmir", "bursa", "antalya", "kocaeli", "konya", "adana", "eskişehir",
          "london", "berlin", "amsterdam", "new york", "remote", "uzaktan", "location", "address",
          "adres", "şehir"]

STOPWORDS = set("""a an and are as at be by for from has have in is it of on or our the to we will with
you your this that who what which their they bir ve ile için olarak olan veya da de bu çok en
gibi daha ya ki
hiring looking seeking join team required requirements requirement preferred plus nice must
strong experience years year candidate candidates role position work working ability knowledge
skills including etc company aranan arıyoruz tercih tercihen sahip deneyimli yıl
gereklidir olmak bilgi bilgisi""".split())


def tr_lower(text):
    return text.replace("I", "ı").replace("İ", "i").lower()


def extract_text(path):
    """Return (text, errors)."""
    ext = path.suffix.lower()
    if ext in (".txt", ".md"):
        return path.read_text(encoding="utf-8", errors="replace"), []
    if ext == ".docx":
        try:
            with zipfile.ZipFile(path) as z:
                xml = z.read("word/document.xml").decode("utf-8", errors="replace")
        except (zipfile.BadZipFile, KeyError) as err:
            return "", [f"DOCX could not be read: {err}"]
        xml = re.sub(r"</w:p>", "\n", xml)          # keep paragraph breaks
        xml = re.sub(r"<w:tab/>", "\t", xml)
        text = re.sub(r"<[^>]+>", "", xml)
        return text, []
    if ext == ".pdf":
        try:
            from pypdf import PdfReader
        except ImportError:
            return "", ["pypdf is not installed (pip install pypdf)"]
        try:
            reader = PdfReader(str(path))
            if reader.is_encrypted:
                try:
                    reader.decrypt("")
                except Exception:
                    return "", ["PDF is encrypted"]
            text = "\n\n".join((page.extract_text() or "") for page in reader.pages)
        except Exception as err:
            return "", [f"PDF could not be parsed: {err}"]
        if len(text.strip()) < 50:
            return text, ["No text layer found: the PDF is probably image-based (scanned)"]
        return text, []
    if ext == ".doc":
        return "", ["Legacy .doc is not supported; save it as .docx or .pdf"]
    return "", [f"Unsupported file type: {ext}"]


def analyze(text):
    # Check both the plain and the Turkish lowercase form: "SKILLS" must stay "skills",
    # while "İSTANBUL" must become "istanbul".
    low = text.lower() + "\n" + tr_lower(text)
    a = {}

    found, score = [], 0
    if re.search(r"[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}", low):
        found.append("email"); score += 25
    # At least 10 digits in a phone-like run (the web version also matched dates).
    if any(len(re.sub(r"\D", "", m)) >= 10 for m in re.findall(r"\+?[\d\s().-]{10,}", text)):
        found.append("phone"); score += 25
    if "linkedin" in low:
        found.append("linkedin"); score += 25
    if any(c in low for c in CITIES):
        found.append("location"); score += 25
    missing = [k for k in ("email", "phone", "linkedin", "location") if k not in found]
    a["contact"] = {"score": score, "found": found,
                    "suggestions": [f"Add missing contact info: {', '.join(missing)}"] if missing else []}

    found = [s for s, kws in SECTION_KEYWORDS.items() if any(k in low for k in kws)]
    missing = [s for s in SECTION_KEYWORDS if s not in found]
    a["sections"] = {"score": 25 * len(found), "found": found,
                     "suggestions": [f"Add standard section headings: {', '.join(missing)}"] if missing else []}

    tech = [k for k in TECH_KEYWORDS if re.search(r"(?<![a-z])" + re.escape(k) + r"(?![a-z])", low)]
    verbs = [v for v in ACTION_VERBS if v in low]
    score = min(100, 5 * len(tech) + 10 * len(verbs))
    a["keywords"] = {"score": score, "found": tech, "action_verbs": verbs,
                     "suggestions": ["Use more concrete skills and start bullets with action verbs"] if score < 50 else []}

    words = len(re.findall(r"\w+", text))
    if words < 200:
        score, fb = 40, "too short"
    elif words < 400:
        score, fb = 70, "a bit short"
    elif words > 1500:
        score, fb = 60, "too long"
    else:
        score, fb = 100, "good length"
    a["length"] = {"score": score, "word_count": words, "feedback": fb,
                   "suggestions": ["Aim for 400-1000 words"] if score < 100 else []}

    score, sugg = 100, []
    if re.search(r"[\x00-\x08\x0B\x0C\x0E-\x1F]", text):
        score -= 30; sugg.append("Remove special/control characters (often from fancy templates)")
    if len(re.findall(r"^\s*[•\-\*▪●◦]", text, re.M)) < 5:
        score -= 20; sugg.append("Use bullet points for achievements")
    a["format"] = {"score": max(0, score), "suggestions": sugg}
    return a


def job_match(cv_text, job_text):
    cv_low = cv_text.lower() + "\n" + tr_lower(cv_text)
    job_low = tr_lower(job_text) if re.search(r"[ğışçöüĞİŞÇÖÜ]", job_text) else job_text.lower()
    tokens = re.findall(r"[a-zçğıöşü0-9+#./]{2,}", job_low)
    counts = {}
    for t in tokens:
        t = t.strip("./")
        if len(t) < 2 or t in STOPWORDS or t.isdigit():
            continue
        counts[t] = counts.get(t, 0) + 1
    terms = [t for t, _ in sorted(counts.items(), key=lambda kv: -kv[1])][:30]
    present = [t for t in terms if re.search(r"(?<![a-z0-9])" + re.escape(t) + r"(?![a-z0-9])", cv_low)]
    missing = [t for t in terms if t not in present]
    pct = round(100 * len(present) / len(terms)) if terms else 0
    return {"match_percent": pct, "present": present, "missing": missing}


def total(a):
    return round(sum(a[k]["score"] / 100 * w for k, w in WEIGHTS.items()))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cv_file")
    ap.add_argument("--job", help="text file with the job posting, to check keyword match")
    ap.add_argument("--json", action="store_true", help="print JSON")
    ap.add_argument("--dump-text", action="store_true", help="only print the extracted text")
    args = ap.parse_args()

    path = Path(args.cv_file)
    if not path.exists():
        sys.exit(f"error: {path} not found")
    text, errors = extract_text(path)
    text = text.strip()

    if args.dump_text:
        print(text)
        sys.exit(0 if text else 2)

    if len(text) < 50:
        result = {"score": 0, "error": True, "messages": errors or ["No text could be extracted"]}
        print(json.dumps(result, ensure_ascii=False, indent=2) if args.json
              else "No text could be extracted: " + "; ".join(result["messages"]) +
              "\nATS systems cannot read this file either. Rebuild it as a text-based PDF or DOCX.")
        sys.exit(2)

    a = analyze(text)
    result = {"score": total(a), "breakdown": a}
    if args.job:
        result["job_match"] = job_match(text, Path(args.job).read_text(encoding="utf-8", errors="replace"))

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return

    print(f"ATS score: {result['score']}/100")
    for k, w in WEIGHTS.items():
        s = a[k]
        extra = f" ({s['word_count']} words, {s['feedback']})" if k == "length" else ""
        found = f" – found: {', '.join(s['found'])}" if s.get("found") else ""
        print(f"  {k:<9} {s['score']:>3}/100 (weight {w}){extra}{found}")
    sugg = list(dict.fromkeys(x for k in WEIGHTS for x in a[k]["suggestions"]))
    if sugg:
        print("Suggestions:")
        for x in sugg:
            print(f"  - {x}")
    if "job_match" in result:
        j = result["job_match"]
        print(f"Job posting keyword match: {j['match_percent']}%")
        if j["missing"]:
            print(f"  Missing from CV: {', '.join(j['missing'])}")


if __name__ == "__main__":
    main()
