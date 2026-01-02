# TruScholar OCR Platform

Monorepo containing OCR and signed URL services for university tabulation digitization.

## Services

### 1. tr-ocr-processor
- Processes uploaded PDF tabulation registers
- Uses OCR + LLM extraction
- Outputs structured Excel files

### 2. signed-url-backend
- Generates signed URLs for secure PDF upload to GCS
- Used by scanning teams / upload UI

## Tech Stack
- Python
- Google Cloud Functions (Gen2)
- Google Cloud Storage
- Gemini / LLM-based extraction

## Deployment
Each service is deployed independently using `gcloud functions deploy`.

