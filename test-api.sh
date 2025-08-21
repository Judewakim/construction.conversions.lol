#!/bin/bash

# Simple API testing script for local development

echo "Testing Backend API..."

# Test health endpoint
echo "1. Testing /ping endpoint:"
curl -s http://localhost:8000/ping | jq .
echo ""

# Test presigned upload with dummy JWT
echo "2. Testing /uploads/presign endpoint (with dummy JWT):"
DUMMY_JWT="eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJ0ZXN0LXVzZXIiLCJlbWFpbCI6InRlc3RAZXhhbXBsZS5jb20ifQ.dummy"

curl -s -X POST http://localhost:8000/uploads/presign \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $DUMMY_JWT" \
  -d '{"filename": "test.pdf", "contentType": "application/pdf"}' | jq .
echo ""

echo "Note: Presigned upload will fail with dummy JWT - replace with real Cognito token for full testing"