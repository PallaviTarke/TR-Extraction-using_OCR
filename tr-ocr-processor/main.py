import functions_framework
import pandas as pd
from google.cloud import storage
from google.cloud import documentai_v1 as documentai
from utils.llm_extractor import extract_fields_with_gemini
from pypdf import PdfReader, PdfWriter
from datetime import datetime
import json
import traceback
import os

PROJECT_ID = "project-pallavi-tarke"
PROCESSOR_ID = os.environ["PROCESSOR_ID"]

OUTPUT_BUCKET = "tr-processed-excel"
DEBUG_BUCKET = "tr-processed-excel"

CHUNK_SIZE = 25  # SAFE (< 30)


@functions_framework.cloud_event
def process_tr_pdf(cloud_event):
    print("🔹 Function triggered")

    data = cloud_event.data
    file_name = data["name"]
    bucket_name = data["bucket"]

    if not file_name.lower().endswith(".pdf"):
        print("⚠️ Not a PDF, skipping")
        return

    print(f"📄 Processing PDF: {file_name}")

    storage_client = storage.Client()
    safe_name = file_name.replace("/", "_")

    # ---------- DOWNLOAD PDF ----------
    try:
        local_pdf = "/tmp/input.pdf"
        storage_client.bucket(bucket_name).blob(file_name).download_to_filename(local_pdf)
        print("✅ PDF downloaded")
    except Exception:
        print("❌ PDF DOWNLOAD FAILED")
        traceback.print_exc()
        return

    # ---------- OCR WITH PDF SPLITTING ----------
    try:
        print("🔍 Starting OCR with chunking")

        reader = PdfReader(local_pdf)
        total_pages = len(reader.pages)
        print(f"📄 Total pages: {total_pages}")

        client = documentai.DocumentProcessorServiceClient()
        processor = f"projects/{PROJECT_ID}/locations/us/processors/{PROCESSOR_ID}"

        full_ocr_text = ""

        for start in range(0, total_pages, CHUNK_SIZE):
            writer = PdfWriter()
            end = min(start + CHUNK_SIZE, total_pages)

            for i in range(start, end):
                writer.add_page(reader.pages[i])

            chunk_path = f"/tmp/chunk_{start}.pdf"
            with open(chunk_path, "wb") as f:
                writer.write(f)

            print(f"➡️ OCR pages {start + 1}–{end}")

            with open(chunk_path, "rb") as f:
                raw_doc = documentai.RawDocument(
                    content=f.read(),
                    mime_type="application/pdf"
                )

            result = client.process_document(
                request=documentai.ProcessRequest(
                    name=processor,
                    raw_document=raw_doc
                )
            )

            full_ocr_text += "\n" + (result.document.text or "")

        # Save OCR debug
        ocr_debug_path = f"debug/ocr/{safe_name}.txt"
        storage_client.bucket(DEBUG_BUCKET).blob(ocr_debug_path).upload_from_string(
            full_ocr_text,
            content_type="text/plain"
        )

        print("✅ OCR completed & stored")

    except Exception:
        print("❌ OCR FAILED")
        traceback.print_exc()
        return

    # ---------- GEMINI EXTRACTION ----------
    try:
        print("🤖 Sending OCR text to Gemini")

        structured_data = extract_fields_with_gemini(full_ocr_text)
        students = structured_data.get("Students", [])

        if not students:
            raise ValueError("No students extracted")

        gemini_debug_path = f"debug/gemini/{safe_name}.json"
        storage_client.bucket(DEBUG_BUCKET).blob(gemini_debug_path).upload_from_string(
            json.dumps(structured_data, indent=2),
            content_type="application/json"
        )

        print(f"✅ Gemini extracted {len(students)} students")

    except Exception:
        print("❌ GEMINI EXTRACTION FAILED")
        traceback.print_exc()
        return

    # ---------- EXCEL ----------
    try:
        print("📊 Creating Excel")

        pdf_url = f"https://storage.googleapis.com/{bucket_name}/{file_name}"

        rows = []
        for s in students:
            rows.append({
                "University": structured_data.get("University", ""),
                "Admission_Batch": structured_data.get("Admission_Batch", ""),
                "Examination_Year": structured_data.get("Examination_Year", ""),
                "Name": s.get("Name", ""),
                "Roll No": s.get("Roll No", ""),
                "College No": s.get("College No", ""),
                "Registration No": s.get("Registration No", ""),
                "Stream": s.get("Stream", ""),
                "Core": s.get("Core", ""),
                "PDF_URL": pdf_url
            })

        df = pd.DataFrame(rows)
        local_excel = "/tmp/tr_students.xlsx"
        df.to_excel(local_excel, index=False)

        print("✅ Excel created")

    except Exception:
        print("❌ EXCEL CREATION FAILED")
        traceback.print_exc()
        return

    # ---------- UPLOAD EXCEL ----------
    try:
        timestamp = datetime.now().strftime("%Y-%m-%d_%H%M%S")
        output_name = f"{timestamp}_{safe_name.replace('.pdf','')}_students.xlsx"

        storage_client.bucket(OUTPUT_BUCKET).blob(output_name).upload_from_filename(
            local_excel
        )

        print(f"🎉 Excel uploaded → {output_name}")

    except Exception:
        print("❌ EXCEL UPLOAD FAILED")
        traceback.print_exc()
