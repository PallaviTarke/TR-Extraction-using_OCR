import vertexai
from vertexai.generative_models import GenerativeModel
import json
import re

PROJECT_ID = "project-pallavi-tarke"
LOCATION = "us-central1"


def extract_fields_with_gemini(ocr_text: str):
    """
    SAFE HYBRID EXTRACTION:
    - Header fields → REGEX (authoritative)
    - Student rows → GEMINI
    """

    vertexai.init(project=PROJECT_ID, location=LOCATION)
    model = GenerativeModel("gemini-2.5-flash")

    # ---------- HEADER RULES ----------
    rule_data = {
        "University": "",
        "Admission_Batch": "",
        "Examination_Year": "",
        "Stream": "",
        "Core": ""
    }

    header = ocr_text[:5000].upper()

    m = re.search(r"[A-Z\s]+AUTONOMOUS\s+COLLEGE[, ]+[A-Z\s]+", header)
    if m:
        rule_data["University"] = m.group(0).title()

    m = re.search(r"ADMISSION\s*BATCH\s*[-:]\s*(\d{4})", header)
    if m:
        rule_data["Admission_Batch"] = m.group(1)

    m = re.search(r"FINAL\s+TABULATION\s+REGISTER\s*[-:]\s*(\d{4})", header)
    if m:
        rule_data["Examination_Year"] = m.group(1)

    m = re.search(
        r"STREAM\s*[:\-]?\s*(SCIENCE|ARTS|COMMERCE|ENGINEERING|MEDICAL)",
        header
    )
    if m:
        rule_data["Stream"] = m.group(1).title()

    m = re.search(
        r"CORE\s*[:\-]?\s*([A-Z ]+?)(?=\s*STREAM|\s*ROLL|\s*$)",
        header
    )
    if m:
        rule_data["Core"] = m.group(1).title().strip()

    # ---------- GEMINI (STUDENTS ONLY) ----------
    prompt = f"""
Extract student-wise data from a University Tabulation Register.

Rules:
- Do NOT guess values
- College No ≠ Registration No
- Stream & Core come from header
- Return STRICT JSON ONLY

JSON FORMAT:
{{
  "University": "",
  "Admission_Batch": "",
  "Examination_Year": "",
  "Students": [
    {{
      "Name": "",
      "Roll No": "",
      "College No": "",
      "Registration No": "",
      "Stream": "",
      "Core": ""
    }}
  ]
}}

OCR TEXT:
{ocr_text[:12000]}
"""

    response = model.generate_content(
        prompt,
        generation_config={
            "temperature": 0,
            "max_output_tokens": 2048
        }
    )

    raw = response.text.strip()
    match = re.search(r"\{.*\}", raw, re.DOTALL)
    if not match:
        raise ValueError("Gemini did not return JSON")

    data = json.loads(match.group(0))

    # ---------- FINAL MERGE ----------
    for k in ["University", "Admission_Batch", "Examination_Year"]:
        if not data.get(k):
            data[k] = rule_data[k]

    for student in data.get("Students", []):
        if rule_data["Stream"]:
            student["Stream"] = rule_data["Stream"]
        if rule_data["Core"]:
            student["Core"] = rule_data["Core"]

    return data
