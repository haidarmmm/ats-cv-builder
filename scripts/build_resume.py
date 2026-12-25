#!/usr/bin/env python3
"""Offline single-column approved-content writer. No networking or invented text."""
import argparse
import json
from pathlib import Path
import re
import sys
import unicodedata

THEMES={"classic":"374151","modern":"155E75","executive":"1E3A5F","technology":"0F766E"}
ENTRY_KEYS={"heading","subheading","dates","paragraphs","bullets"}

def check_text(v, length=4000, optional=True):
    return isinstance(v,str) and len(v)<=length and (optional or bool(v.strip())) and not any(
        unicodedata.category(c)=="Cc" for c in v)

def check_list(v, count):
    return isinstance(v,list) and len(v)<=count and all(check_text(x,optional=False) for x in v)

def validate(data):
    if not isinstance(data,dict) or set(data)!={"schema_version","language","name","headline","contact","sections"} or type(data["schema_version"]) is not int or data["schema_version"]!=1:
        raise ValueError("Invalid resume schema")
    if not check_text(data["name"],200,False) or not check_text(data["language"],20,False) or not check_text(data["headline"],300) or not check_list(data["contact"],12):
        raise ValueError("Invalid identity or contact fields")
    if not isinstance(data["sections"],list) or not 1<=len(data["sections"])<=30: raise ValueError("Invalid sections")
    for section in data["sections"]:
        if not isinstance(section,dict) or set(section)!={"title","entries"} or not check_text(section["title"],150,False):
            raise ValueError("Invalid section")
        if not isinstance(section["entries"],list) or not 1<=len(section["entries"])<=100: raise ValueError("Invalid entries")
        for e in section["entries"]:
            if not isinstance(e,dict) or set(e)!=ENTRY_KEYS or not all(check_text(e[k],300) for k in ("heading","subheading","dates")) or not check_list(e["paragraphs"],50) or not check_list(e["bullets"],80):
                raise ValueError("Invalid entry")
            if not any(e.values()): raise ValueError("Empty entry")
    return data

def content(data):
    yield data["name"],"name"
    if data["headline"]: yield data["headline"],"headline"
    if data["contact"]: yield " | ".join(data["contact"]),"contact"
    for s in data["sections"]:
        yield s["title"],"section"
        for e in s["entries"]:
            if e["heading"]: yield e["heading"],"entry"
            if e["subheading"] or e["dates"]: yield " | ".join(x for x in [e["subheading"],e["dates"]] if x),"meta"
            for t in e["paragraphs"]: yield t,"body"
            for t in e["bullets"]: yield t,"bullet"

def build_docx(data, theme, output):
    from docx import Document
    from docx.shared import Inches, Pt, RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    d=Document()
    sec=d.sections[0]
    sec.page_width=Inches(8.27); sec.page_height=Inches(11.69)
    sec.top_margin=sec.bottom_margin=Inches(.70)
    sec.left_margin=sec.right_margin=Inches(.75)
    normal=d.styles["Normal"]; normal.font.name="Arial"; normal.font.size=Pt(10.5)
    normal.paragraph_format.space_after=Pt(5)
    for s in ["Heading 1","Heading 2","Title"]:
        d.styles[s].font.name="Arial"; d.styles[s].font.color.rgb=RGBColor.from_string(THEMES[theme])
    d.styles["Heading 1"].font.size=Pt(13); d.styles["Heading 2"].font.size=Pt(11)
    d.styles["Title"].font.size=Pt(24)
    rtl=data["language"].split("-")[0].lower() in {"ar","he","fa","ur"}
    for text, role in content(data):
        style={"name":"Title","section":"Heading 1","entry":"Heading 2","bullet":"List Bullet"}.get(role,"Normal")
        p=d.add_paragraph(style=style)
        # Keep headings and metadata with following content, but do not chain every bullet.
        if role in {"name","headline","section","entry","meta"}: p.paragraph_format.keep_with_next=True
        run=p.add_run(text)
        if role=="headline": run.bold=True; run.font.size=Pt(12)
        if role=="contact": run.font.size=Pt(9)
        if role=="meta": run.italic=True
        if rtl:
            p.alignment=WD_ALIGN_PARAGRAPH.RIGHT
            bidi=OxmlElement("w:bidi"); p._p.get_or_add_pPr().append(bidi)
            rprops=run._r.get_or_add_rPr()
            r=OxmlElement("w:rtl"); rprops.append(r)
            fonts=OxmlElement("w:rFonts"); fonts.set(qn("w:cs"),"Arial"); rprops.append(fonts)
    d.save(output)

def is_latin_pdf(text):
    for c in text:
        if c.isalpha() and "LATIN" not in unicodedata.name(c,""):
            return False
        if unicodedata.bidirectional(c) in {"R","AL","AN","RLE","RLO","RLI"}:
            return False
    return True

def build_pdf(data, theme, output):
    if not all(is_latin_pdf(t) for t,_ in content(data)):
        raise ValueError("Fallback PDF only supports Latin-script text; use a shaping-aware host renderer")
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.platypus import SimpleDocTemplate, Paragraph
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from xml.sax.saxutils import escape
    font_candidates=[Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),Path("/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf")]
    font=next((p for p in font_candidates if p.exists()),None)
    if font is None: raise ValueError("Latin PDF font unavailable; use host renderer")
    pdfmetrics.registerFont(TTFont("CV-Regular",str(font)))
    bold=font.with_name(font.name.replace("Sans.ttf","Sans-Bold.ttf").replace("Regular.ttf","Bold.ttf"))
    if bold.exists(): pdfmetrics.registerFont(TTFont("CV-Bold",str(bold)))
    else: pdfmetrics.registerFont(TTFont("CV-Bold",str(font)))
    if any(ord(c) not in pdfmetrics.getFont("CV-Regular").face.charToGlyph for t,_ in content(data) for c in t if c.strip()):
        raise ValueError("Unsupported glyph in PDF fallback font; use host renderer")
    accent=colors.HexColor("#"+THEMES[theme])
    styles={}
    for role,size,leading,after,before,heavy in [
        ("name",23,27,3,0,True),("headline",12,15,4,0,True),("contact",9,12,8,0,False),
        ("section",13,16,4,9,True),("entry",11,14,2,4,True),("meta",9.5,12,3,0,False),
        ("body",10.5,14,5,0,False),("bullet",10.5,14,3,0,False)]:
        styles[role]=ParagraphStyle(role,fontName="CV-Bold" if heavy else "CV-Regular", fontSize=size,leading=leading,
             spaceAfter=after,spaceBefore=before,textColor=accent if role in {"name","section","entry"} else colors.HexColor("#202124"),
             keepWithNext=role in {"name","headline","section","entry","meta"},
             leftIndent=12 if role=="bullet" else 0,firstLineIndent=-9 if role=="bullet" else 0)
    story=[Paragraph(escape(("• " if role=="bullet" else "")+t),styles[role]) for t,role in content(data)]
    SimpleDocTemplate(str(output),pagesize=A4,leftMargin=54,rightMargin=54,topMargin=50,bottomMargin=50,
                      title=data["name"],author=data["name"]).build(story)

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument("input",type=Path)
    p.add_argument("--format",choices=["docx","pdf"],required=True); p.add_argument("--theme",choices=THEMES,default="classic")
    p.add_argument("--output",type=Path,required=True); args=p.parse_args()
    try:
        if args.input.stat().st_size>1_000_000: raise ValueError("Resume JSON exceeds 1 MB")
        data=validate(json.loads(args.input.read_text(encoding="utf-8")))
        if args.output.suffix.lower()!="."+args.format or args.output.exists(): raise ValueError("Output extension mismatch or file already exists; choose a new path")
        (build_docx if args.format=="docx" else build_pdf)(data,args.theme,args.output)
        print("Created "+str(args.output))
    except (ImportError,ValueError,OSError) as e:
        print("Export unavailable: "+str(e),file=sys.stderr); return 1
    return 0
if __name__=="__main__": raise SystemExit(main())
