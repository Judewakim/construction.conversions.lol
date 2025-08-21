# SQS Worker

Python worker service that processes S3 upload events from SQS queue and performs OCR on documents.

## Features

- Long-polling SQS with 20s wait time and 120s visibility timeout
- PDF text extraction using pdfplumber (no Tesseract required)
- CSV parsing and data extraction
- Supabase integration for document status updates
- Graceful shutdown handling (SIGTERM/SIGINT)
- Robust error handling with retry mechanism

## Workflow

1. **Poll SQS** - Long poll for S3 event messages
2. **Parse Event** - Extract bucket and object key from S3 event
3. **Find Document** - Look up document record by S3 key in Supabase
4. **Update Status** - Set document status to "processing"
5. **Download File** - Download S3 object to temporary file
6. **Process Document** - Extract text/data based on file type:
   - **PDF**: Extract text from first 5 pages using pdfplumber
   - **CSV**: Parse rows and convert to JSON
7. **Update Database** - Store extracted data and set status to "processed"
8. **Clean Up** - Delete SQS message and temporary files

## Local Development

### Run with Docker Compose
```bash
# From project root
docker-compose up worker --build
```

### Run Standalone
```bash
cd apps/worker
pip install -r requirements.txt
python worker.py
```

### Run in Dev Mode (Test with Sample Event)
```bash
cd apps/worker
python worker.py --dev
```
This processes a sample S3 event without requiring SQS.

## Testing

### Send Test Message to SQS

You can test the worker by sending a fake S3 event message to your SQS queue:

```bash
# Using AWS CLI
aws sqs send-message \
  --queue-url "YOUR_SQS_QUEUE_URL" \
  --message-body '{
    "Records": [{
      "s3": {
        "bucket": {"name": "your-bucket-name"},
        "object": {"key": "uploads/user123/test-document.pdf"}
      }
    }]
  }'

# Or simple test format
aws sqs send-message \
  --queue-url "YOUR_SQS_QUEUE_URL" \
  --message-body '{
    "bucket": "your-bucket-name",
    "key": "uploads/user123/test-document.pdf"
  }'
```

### Test Document Processing

1. Upload a document via the backend API to get a document record
2. Send an SQS message with the S3 key
3. Watch worker logs to see processing steps
4. Check document status in Supabase

## Environment Variables

The worker uses the same environment variables as defined in `example.env`:

- `AWS_REGION`, `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`
- `SQS_QUEUE_URL`
- `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`

## Error Handling

- **Processing Errors**: Document status set to "error" with error message
- **Message Failures**: Messages remain in queue and retry after visibility timeout
- **Graceful Shutdown**: SIGTERM/SIGINT signals trigger clean shutdown
- **Temporary Files**: Always cleaned up, even on errors

## Deployment

### Render Background Worker
1. Create Background Worker service
2. Set build command: `pip install -r requirements.txt`
3. Set start command: `python worker.py`
4. Add environment variables
5. Deploy from `apps/worker` directory

## Logs

Worker outputs structured JSON logs with:
- Message processing status
- Document processing steps
- Error details and stack traces
- Performance metrics

Example log output:
```
2024-01-15 10:30:00 - INFO - Starting worker, polling queue: https://sqs...
2024-01-15 10:30:20 - INFO - Received message: abc123
2024-01-15 10:30:21 - INFO - Processing S3 object: s3://bucket/uploads/user/doc.pdf
2024-01-15 10:30:22 - INFO - Set document doc-id status to processing
2024-01-15 10:30:25 - INFO - Downloaded uploads/user/doc.pdf to /tmp/tmpfile
2024-01-15 10:30:27 - INFO - Extracted data from document doc-id
2024-01-15 10:30:28 - INFO - Updated document doc-id with extracted data
2024-01-15 10:30:28 - INFO - Deleted message: abc123
```