# SaaS Monorepo

A modern SaaS application built with Next.js frontend, FastAPI backend, and Python SQS worker.

## Architecture

- **Frontend** (`apps/frontend`): Next.js with TypeScript → Deploy to Vercel
- **Backend** (`apps/backend`): FastAPI with Python 3.11 → Deploy to Render
- **Worker** (`apps/worker`): Python 3.11 SQS worker → Deploy to Render
- **Shared** (`shared/`): Shared code and utilities
- **Infrastructure** (`infra/`): Infrastructure as code

## Local Development

### Prerequisites

- Node.js 18+
- Python 3.11+
- Docker & Docker Compose

### Setup

1. Clone the repository
2. Copy environment files:
   ```bash
   cp apps/backend/example.env apps/backend/.env
   cp apps/worker/example.env apps/worker/.env
   ```
3. Fill in your environment variables in the `.env` files

### Running Services

**Frontend (Next.js):**
```bash
cd apps/frontend
npm install
npm run dev
```
Runs on http://localhost:3000

**Backend + Worker (Docker):**
```bash
docker compose up --build
```
- Backend runs on http://localhost:8000
- Worker runs in background
- Uses `.env.example` files with placeholder values

## Environment Variables

### AWS Configuration
- `AWS_REGION`: AWS region for services
- `AWS_ACCESS_KEY_ID`: AWS access key
- `AWS_SECRET_ACCESS_KEY`: AWS secret key
- `S3_BUCKET_NAME`: S3 bucket for file uploads
- `S3_UPLOAD_PREFIX`: Prefix for uploaded files (default: uploads/)
- `SQS_QUEUE_URL`: SQS queue URL for background jobs

### Cognito Authentication
- `COGNITO_USER_POOL_ID`: Cognito User Pool ID
- `COGNITO_CLIENT_ID`: Cognito App Client ID
- `COGNITO_JWKS_URL`: JWT verification endpoint
- `COGNITO_ISSUER`: JWT issuer URL
- `COGNITO_AUDIENCE`: JWT audience (same as client_id)

### Backend API
- `BACKEND_PORT`: Port for FastAPI server (default: 8000)
- `BACKEND_CORS_ORIGINS`: Comma-separated allowed origins

### Supabase Database
- `SUPABASE_URL`: Supabase project URL
- `SUPABASE_SERVICE_ROLE_KEY`: Service role key (backend/worker only)
- `SUPABASE_ANON_KEY`: Anonymous key (documented for reference)

### Security & Misc
- `JWT_ALGORITHMS`: JWT verification algorithm (default: RS256)
- `MAX_UPLOAD_BYTES`: Maximum file upload size (default: 10MB)
- `APP_ENV`: Application environment (dev/staging/prod)

## API Endpoints

### Backend API (http://localhost:8000)
- `GET /ping` - Health check
- `POST /uploads/presign` - Get S3 presigned upload URL (auth required)
- `GET /documents/{id}` - Get document details (auth required)
- `PATCH /documents/{id}` - Update document fields (auth required)
- `POST /documents/{id}/approve` - Approve document for QuickBooks sync (auth required)

### Example: Get Presigned Upload URL
```bash
curl -X POST http://localhost:8000/uploads/presign \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -d '{"filename": "invoice.pdf", "contentType": "application/pdf"}'
```

## Application Flow

1. **Frontend**: Users interact with Next.js app hosted on Vercel
2. **Authentication**: Cognito handles user auth, JWT tokens validate requests
3. **API**: FastAPI backend processes requests, stores data in Supabase
4. **Background Jobs**: Backend queues tasks to SQS, worker processes them
5. **File Storage**: S3 handles file uploads with presigned URLs

## Deployment

### Frontend (Vercel)
- Connect GitHub repo to Vercel
- Set build command: `cd apps/frontend && npm run build`
- Set environment variables in Vercel dashboard

### Backend (Render)
- Create Web Service from `apps/backend`
- Set build command: `pip install -r requirements.txt`
- Set start command: `uvicorn main:app --host 0.0.0.0 --port $PORT`
- Add environment variables

### Worker (Render)
- Create Background Worker from `apps/worker`
- Set build command: `pip install -r requirements.txt`
- Set start command: `python main.py`
- Add environment variables

## Database Setup

Create the following table in Supabase:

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

## Testing

### Test Backend Health
```bash
curl http://localhost:8000/ping
# Expected: {"status":"ok"}
```

### Test Presigned Upload (with dummy JWT)
```bash
# Create a dummy JWT for testing (replace with real token in production)
DUMMY_JWT="eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJ0ZXN0LXVzZXIiLCJlbWFpbCI6InRlc3RAZXhhbXBsZS5jb20ifQ.dummy"

curl -X POST http://localhost:8000/uploads/presign \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $DUMMY_JWT" \
  -d '{"filename": "test.pdf", "contentType": "application/pdf"}'
```

### Test Worker Locally

Create a test event file:
```bash
# Create test-event.json
echo '{
  "Records": [{
    "s3": {
      "bucket": {"name": "test-bucket"},
      "object": {"key": "uploads/test-user/test-document.pdf"}
    }
  }]
}' > test-event.json
```

Run worker in dev mode:
```bash
cd apps/worker
python -c "
import json
from worker import process_message
with open('../test-event.json') as f:
    event = json.load(f)
    message = {'Body': json.dumps(event)}
    process_message(message)
"
```

## S3 → SQS Setup

Configure S3 bucket event notifications to send object creation events to your SQS queue. This triggers the worker to process uploaded documents.