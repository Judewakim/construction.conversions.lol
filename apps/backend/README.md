# Backend API

FastAPI backend with Cognito JWT authentication, S3 presigned URLs, and Supabase integration.

## API Endpoints

### Health Check
```bash
GET /ping
```

### Authentication
All protected endpoints require `Authorization: Bearer <jwt_token>` header.

### Uploads
```bash
# Get presigned upload URL
POST /uploads/presign
Content-Type: application/json
Authorization: Bearer <jwt_token>

{
  "filename": "invoice.pdf",
  "contentType": "application/pdf"
}

# Response
{
  "uploadUrl": "https://s3.amazonaws.com/...",
  "key": "uploads/user123/uuid-invoice.pdf",
  "documentId": "doc-uuid"
}
```

### Documents
```bash
# Get document
GET /documents/{id}
Authorization: Bearer <jwt_token>

# Update document
PATCH /documents/{id}
Content-Type: application/json
Authorization: Bearer <jwt_token>

{
  "vendor": "ACME Corp",
  "date": "2024-01-15",
  "total": 1250.00,
  "lineItems": [
    {"description": "Service", "amount": 1250.00}
  ]
}

# Approve document (stub)
POST /documents/{id}/approve
Authorization: Bearer <jwt_token>
```

## Example Usage

```bash
# 1. Get presigned URL
curl -X POST http://localhost:8000/uploads/presign \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -d '{"filename": "invoice.pdf", "contentType": "application/pdf"}'

# 2. Upload file to S3 (use uploadUrl from step 1)
curl -X PUT "PRESIGNED_URL_FROM_STEP_1" \
  -H "Content-Type: application/pdf" \
  --data-binary @invoice.pdf

# 3. Get document status
curl -X GET http://localhost:8000/documents/DOCUMENT_ID \
  -H "Authorization: Bearer YOUR_JWT_TOKEN"

# 4. Update document
curl -X PATCH http://localhost:8000/documents/DOCUMENT_ID \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -d '{"vendor": "ACME Corp", "total": 1250.00}'

# 5. Approve document
curl -X POST http://localhost:8000/documents/DOCUMENT_ID/approve \
  -H "Authorization: Bearer YOUR_JWT_TOKEN"
```

## Database Schema

The API expects a `documents` table in Supabase with:

```sql
CREATE TABLE documents (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id TEXT NOT NULL,
  s3_key TEXT NOT NULL,
  original_filename TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'upload_url_issued',
  created_at TIMESTAMPTZ DEFAULT NOW(),
  updated_at TIMESTAMPTZ DEFAULT NOW(),
  extracted_json JSONB,
  error TEXT,
  vendor TEXT,
  date TEXT,
  total DECIMAL,
  line_items JSONB
);
```

## S3 → SQS Integration

After file upload to S3, configure S3 bucket notifications to send events to SQS queue. The worker service will process these events for document extraction.

## Development

```bash
# Install dependencies
pip install -r requirements.txt

# Run locally
python main.py

# Or with uvicorn
uvicorn main:app --reload --port 8000
```