from flask import Flask, request, jsonify
from google.cloud import storage
from google.auth import default
from google.auth import impersonated_credentials
from datetime import timedelta
import uuid
import os

app = Flask(__name__)

BUCKET = "tr-raw-scans-pdf"
SERVICE_ACCOUNT = "428456782983-compute@developer.gserviceaccount.com"

@app.route("/generate-upload-url", methods=["POST", "OPTIONS"])
def generate_upload_url():

    if request.method == "OPTIONS":
        response = jsonify({})
        response.headers.add("Access-Control-Allow-Origin", "*")
        response.headers.add("Access-Control-Allow-Methods", "POST, OPTIONS")
        response.headers.add("Access-Control-Allow-Headers", "Content-Type")
        return response, 200

    try:
        data = request.get_json(force=True)
        university = data.get("university", "university_ABC")
        college = data.get("college", "college_01")
        filename = data.get("filename")

        if not filename or not filename.lower().endswith(".pdf"):
            return jsonify({"error": "Invalid PDF filename"}), 400

        object_name = f"{university}/{college}/{uuid.uuid4()}_{filename}"

        # 🔐 Use IAM SignBlob via impersonation
        source_credentials, _ = default()

        target_credentials = impersonated_credentials.Credentials(
            source_credentials=source_credentials,
            target_principal=SERVICE_ACCOUNT,
            target_scopes=["https://www.googleapis.com/auth/cloud-platform"],
            lifetime=3600,
        )

        storage_client = storage.Client(credentials=target_credentials)
        bucket = storage_client.bucket(BUCKET)
        blob = bucket.blob(object_name)

        upload_url = blob.generate_signed_url(
            version="v4",
            expiration=timedelta(minutes=15),
            method="PUT",
            content_type="application/pdf",
        )

        response = jsonify({
            "upload_url": upload_url,
            "object_path": object_name
        })
        response.headers.add("Access-Control-Allow-Origin", "*")
        return response

    except Exception as e:
        return jsonify({"error": str(e)}), 500
