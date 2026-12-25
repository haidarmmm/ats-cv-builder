#!/usr/bin/env python3
"""Offline ATS diagnostics: actual extraction and conservative mechanical checks."""
import argparse
import json
from pathlib import Path
import re
import sys
import unicodedata
import zipfile
import xml.etree.ElementTree as ET

MAX_FILE = 20_000_000
MAX_XML = 10_000_000
NS = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
W = "{" + NS["w"] + "}"
HEADINGS = {
 "summary": {"summary", "professional summary", "profile", "career objective", "objective", "نبذة مهنية", "الملخص المهني"},
 "experience": {"experience", "work experience", "professional experience", "employment history", "خبرة العمل", "الخبرات المهنية", "الخبرة العملية"},
 "skills": {"skills", "technical skills", "core competencies", "key skills", "المهارات", "المهارات التقنية"},
 "education": {"education", "academic qualifications", "التعليم", "المؤهلات العلمية"},
 "certifications": {"certifications", "certificates", "training", "الشهادات", "الدورات التدريبية"},
 "projects": {"projects", "selected projects", "portfolio", "المشاريع"},
 "languages": {"languages", "اللغات"},
}

def norm(s):
    s = unicodedata.normalize("NFKC", s).casefold()
    return " ".join(s.split())

def read_xml(z, path):
    info = z.getinfo(path)
    if info.file_size > MAX_XML:
        raise ValueError("Document XML is too large")
    raw = z.read(info)
    if re.search(br"<!\s*(?:DOCTYPE|ENTITY)", raw, re.I):
        raise ValueError("Unsafe XML document")
    return ET.fromstring(raw)

def docx(path):
    with zipfile.ZipFile(path) as z:
        if sum(i.file_size for i in z.infolist()) > 80_000_000:
            raise ValueError("DOCX decompressed size exceeds limit")
        root = read_xml(z, "word/document.xml")
        text = "\n".join("".join(n.text or "" for n in p.iter(W+"t")) for p in root.iter(W+"p"))
        risks = []
        if root.find(".//w:tbl", NS) is not None: risks.append("Table-based layout present")
        if root.find(".//w:txbxContent", NS) is not None: risks.append("Text box present")
        if root.find(".//w:drawing", NS) is not None or root.find(".//w:pict", NS) is not None:
            risks.append("Drawing/image present; ensure it contains no essential information")
        for n in root.iter(W+"cols"):
            if int(n.get(W+"num","1")) > 1 or len(list(n.iter(W+"col"))) > 1:
                risks.append("Multiple columns present"); break
        for name in z.namelist():
            if re.fullmatch(r"word/(header|footer)\d+\.xml", name):
                r = read_xml(z,name)
                if any((n.text or "").strip() for n in r.iter(W+"t")):
                    risks.append("Text in header/footer; verify contact details are also in body"); break
        if any(n.get(W+"val","true") not in {"false","0","off"} for n in root.iter(W+"vanish")):
            risks.append("Hidden text present")
        return text, risks, True

def extract(path):
    if path.stat().st_size > MAX_FILE: raise ValueError("File exceeds 20 MB diagnostic limit")
    ext = path.suffix.casefold()
    if ext == ".docx": return docx(path)
    if ext == ".txt": return path.read_text(encoding="utf-8-sig"), [], False
    if ext == ".pdf":
        try:
            from pypdf import PdfReader
        except ImportError as e:
            raise ValueError("PDF parser unavailable; use host PDF tools") from e
        with path.open("rb") as f:
            reader = PdfReader(f)
            if reader.is_encrypted: raise ValueError("Encrypted PDF; provide accessible authorized copy")
            if len(reader.pages) > 100: raise ValueError("PDF exceeds page limit")
            text = "\n".join(p.extract_text() or "" for p in reader.pages)
        return text, [], False
    raise ValueError("Supported formats: .docx, .pdf, .txt")

def evaluate(text, risks, layout_known, terms=None):
    checks = []
    def add(key, status, detail, weight=1):
        checks.append({"check":key,"status":status,"detail":detail,"weight":weight})
    words = re.findall(r"[^\W_]+",text)
    add("extractable_text","pass" if len(words)>=25 else "fail",
        f"{len(words)} extracted tokens; short or image-only content requires review",3)
    # These are exact heading labels, not claims about the content underneath them.
    headings = {norm(line.strip(" :–—\t")) for line in text.splitlines()}
    found = [key for key, labels in HEADINGS.items() if headings & labels]
    add("recognized_headings","pass" if len(found)>=3 else "warn",
        "Recognized English/Arabic headings: "+(", ".join(found) or "none; review other languages/custom labels"),2)
    email = bool(re.search(r"\b[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b",text))
    phone = bool(re.search(r"(?<!\w)\+?\d(?:[ ()-]*\d){7,14}(?!\w)",text))
    add("contact_signals","pass" if email or phone else "warn","Email or phone pattern in extracted body; confirm accuracy",1)
    if layout_known:
        add("docx_layout_signals","pass" if not risks else "warn",
            "No listed XML risks detected" if not risks else "; ".join(risks),3)
    else: add("layout","not_checked","Local text extraction does not establish page layout or reading order",3)
    add("visual_and_semantic_review","not_checked","Render, inspect, and compare approved facts manually",1)
    eligible = [c for c in checks if c["status"]!="not_checked"]
    value = sum(c["weight"]*({"pass":1,"warn":0.5,"fail":0}[c["status"]]) for c in eligible)
    score = round(100*value/sum(c["weight"] for c in eligible)) if eligible else None
    result = {"diagnostic_readiness_estimate":score,"checked_weight":sum(c["weight"] for c in eligible),
              "total_weight":sum(c["weight"] for c in checks),"checks":checks,
              "limitations":"Not a commercial ATS score. A pass is a limited mechanical signal; unknown checks excluded. No semantic, visual, language-proficiency or employer outcome certification."}
    if terms is not None:
        normalized = norm(text)
        rows = [{"term":t,"literal_present":bool(re.search(r"(?<!\w)"+re.escape(norm(t))+r"(?!\w)",normalized))} for t in terms]
        result["literal_keywords"]={"terms":rows,"present":sum(r["literal_present"] for r in rows),
                                    "total":len(rows),"note":"Literal presence only; synonyms, context, and evidence require review."}
    return result

def read_terms(path):
    if path.stat().st_size > 100_000: raise ValueError("Keyword file too large")
    data=json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data,list) or len(data)>300 or any(not isinstance(t,str) or not t.strip() or len(t)>150 for t in data):
        raise ValueError("Expected JSON list of 0–300 nonblank keyword strings")
    return list(dict.fromkeys(t.strip() for t in data))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("file",type=Path); p.add_argument("--terms",type=Path)
    p.add_argument("--extract-text",action="store_true",help="Output extracted text, not diagnostics (private review only)")
    args=p.parse_args()
    try:
        text,risks,known=extract(args.file)
        if args.extract_text: print(text)
        else: print(json.dumps(evaluate(text,risks,known,read_terms(args.terms) if args.terms else None),ensure_ascii=False,indent=2))
    except (OSError,ValueError,RuntimeError,KeyError,TypeError,zipfile.BadZipFile,ET.ParseError) as e:
        print("Unable to analyze: "+type(e).__name__+": "+str(e),file=sys.stderr); return 1
    return 0

if __name__=="__main__": raise SystemExit(main())
