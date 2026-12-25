import copy
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from ats_check import evaluate, extract, read_terms
from build_resume import validate, build_docx, build_pdf, THEMES

HERE=Path(__file__).resolve().parent
TEMPLATE=HERE.parent/"assets/resume-template.json"
SAMPLE=json.loads(TEMPLATE.read_text())
EXPECTED=["Example Candidate","Professional Summary","Work Experience","Employer","2022–Present","Skills"]
HAVE_DOCX=bool(importlib.util.find_spec("docx"))
HAVE_PDF=bool(importlib.util.find_spec("reportlab") and importlib.util.find_spec("pypdf"))

class TestCV(unittest.TestCase):
    def setUp(self):
        self.data=copy.deepcopy(SAMPLE)
        self.temp=tempfile.TemporaryDirectory()
        self.dir=Path(self.temp.name)
    def tearDown(self): self.temp.cleanup()
    def test_valid_schema(self): self.assertEqual(validate(self.data)["name"],"Example Candidate")
    def test_invalid_schema(self):
        self.data["schema_version"]=True
        with self.assertRaises(ValueError): validate(self.data)
    def test_control_chars(self):
        self.data["name"]="Bad\x00Name"
        with self.assertRaises(ValueError): validate(self.data)
    def test_empty_sections(self):
        self.data["sections"]=[]
        with self.assertRaises(ValueError): validate(self.data)
    def test_empty_extraction(self): self.assertEqual(evaluate("",[],False)["checks"][0]["status"],"fail")
    def test_literal_keyword(self):
        result=evaluate("Python and SQL; C++ plus Kubernetes.",[],False,["Python","SQL","C++","Java"])
        self.assertEqual(result["literal_keywords"]["present"],3)
    def test_keyword_boundary(self):
        self.assertEqual(evaluate("JavaScript",[],False,["Java"])["literal_keywords"]["present"],0)
    def test_duplicate_terms(self):
        p=self.dir/"terms.json"; p.write_text('["SQL","SQL"]')
        self.assertEqual(read_terms(p),["SQL"])
    def test_unknown_layout_not_scored(self):
        r=evaluate("Experience\nSkills\nEducation",[],False)
        self.assertEqual(r["checked_weight"],6); self.assertEqual(r["total_weight"],10)
        self.assertEqual(r["checks"][3]["status"],"not_checked")
    def test_arabic_headings(self):
        r=evaluate("الملخص المهني\nالمهارات\nالتعليم",[],False)
        self.assertEqual(r["checks"][1]["status"],"pass")
    @unittest.skipUnless(HAVE_DOCX,"python-docx unavailable")
    def test_docx_all_templates(self):
        for theme in THEMES:
            p=self.dir/(theme+".docx"); build_docx(self.data,theme,p)
            text,risks,known=extract(p)
            for val in EXPECTED: self.assertIn(val,text)
            self.assertTrue(known); self.assertEqual(risks,[])
    @unittest.skipUnless(HAVE_DOCX,"python-docx unavailable")
    def test_docx_layout_warning(self):
        from docx import Document
        d=Document(); d.add_paragraph("Experience"); d.add_table(rows=1,cols=2)
        p=self.dir/"table.docx"; d.save(p)
        self.assertIn("Table-based layout present",extract(p)[1])
    @unittest.skipUnless(HAVE_DOCX,"python-docx unavailable")
    def test_arabic_docx_extract(self):
        self.data["language"]="ar"; self.data["name"]="أحمد محمود"
        self.data["sections"][0]["title"]="الملخص المهني"
        p=self.dir/"arabic.docx"; build_docx(self.data,"classic",p)
        self.assertIn("أحمد محمود",extract(p)[0])
    @unittest.skipUnless(HAVE_PDF,"PDF dependencies unavailable")
    def test_pdf_all_templates(self):
        for theme in THEMES:
            p=self.dir/(theme+".pdf"); build_pdf(self.data,theme,p)
            text,_,known=extract(p)
            for val in EXPECTED: self.assertIn(val,text)
            self.assertFalse(known)
    @unittest.skipUnless(HAVE_PDF,"PDF dependencies unavailable")
    def test_pdf_reject_complex_script(self):
        self.data["name"]="أحمد محمود"
        with self.assertRaises(ValueError): build_pdf(self.data,"classic",self.dir/"bad.pdf")
    def test_cli_no_overwrite(self):
        p=self.dir/"test.docx"; p.write_text("old")
        r=subprocess.run([sys.executable,str(HERE/"build_resume.py"),str(TEMPLATE),"--format","docx","--output",str(p)],capture_output=True)
        self.assertNotEqual(r.returncode,0); self.assertEqual(p.read_text(),"old")
    def test_bad_extension(self):
        p=self.dir/"test.exe"; p.write_text("not a cv")
        with self.assertRaises(ValueError): extract(p)

if __name__=="__main__": unittest.main()
