"""
PDF Parser Agent — Extracts structured text from Resume and JD PDFs.
"""
from PyPDF2 import PdfReader
import re
import json


def extract_text_from_pdf(pdf_file_path):
    """Extract all text from a PDF file."""
    reader = PdfReader(pdf_file_path)
    text = ""
    for page in reader.pages:
        page_text = page.extract_text()
        if page_text:
            text += page_text + "\n"
    return text.strip()


def extract_text_from_pdf_bytes(pdf_bytes):
    """Extract all text from PDF bytes (uploaded file)."""
    import io
    reader = PdfReader(io.BytesIO(pdf_bytes))
    text = ""
    for page in reader.pages:
        page_text = page.extract_text()
        if page_text:
            text += page_text + "\n"
    return text.strip()


def parse_resume(text):
    """Parse resume text into structured sections."""
    sections = {
        "raw_text": text,
        "name": "",
        "contact": "",
        "skills": [],
        "experience": [],
        "education": [],
        "projects": [],
        "certifications": []
    }

    lines = text.split("\n")
    if lines:
        sections["name"] = lines[0].strip()

    # Extract email
    email_match = re.findall(r'[\w.+-]+@[\w-]+\.[\w.-]+', text)
    if email_match:
        sections["contact"] = email_match[0]

    # Extract phone
    phone_match = re.findall(r'[\+]?[\d\s\-\(\)]{10,15}', text)
    if phone_match:
        sections["contact"] += f" | {phone_match[0].strip()}"

    return sections


def parse_jd(text):
    """Parse job description text into structured sections."""
    sections = {
        "raw_text": text,
        "company": "",
        "role": "",
        "requirements": [],
        "responsibilities": [],
        "tech_stack": [],
        "location": "",
        "compensation": ""
    }

    # Try to identify company name (usually in first few lines)
    lines = text.split("\n")
    for line in lines[:10]:
        line = line.strip()
        if any(keyword in line.lower() for keyword in ["corporation", "limited", "ltd", "inc", "company", "pvt"]):
            sections["company"] = line
            break
        if any(keyword in line.lower() for keyword in ["petroleum", "oil", "gas", "tech", "software"]):
            sections["company"] = line
            break

    # Try to identify role
    for line in lines[:15]:
        line = line.strip()
        if any(keyword in line.lower() for keyword in ["officer", "engineer", "developer", "manager", "analyst", "position", "role"]):
            sections["role"] = line
            break

    return sections


def identify_company_and_role(resume_text, jd_text):
    """
    Quick extraction of company name and role for research purposes.
    Returns a dict with company, role, and key details.
    """
    return {
        "resume": parse_resume(resume_text),
        "jd": parse_jd(jd_text),
        "resume_text": resume_text,
        "jd_text": jd_text
    }
