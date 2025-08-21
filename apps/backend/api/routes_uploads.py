from fastapi import APIRouter, Depends, HTTPException, status
from typing import Dict
from models.dto import PresignRequest, PresignResponse
from api.deps_auth import get_current_user
from services.storage import create_presigned_upload_url
from services.documents import create_document

router = APIRouter()

ALLOWED_EXTENSIONS = {".pdf", ".csv"}


@router.post("/presign", response_model=PresignResponse)
async def create_presigned_url(
    request: PresignRequest,
    current_user: Dict[str, str] = Depends(get_current_user)
):
    print(f"DEBUG: Route called with request: {request}")
    # Validate file extension
    filename_lower = request.filename.lower()
    if not any(filename_lower.endswith(ext) for ext in ALLOWED_EXTENSIONS):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only PDF and CSV files are allowed"
        )
    
    # Generate presigned URL
    upload_url, s3_key = create_presigned_upload_url(
        current_user["user_id"],
        request.filename,
        request.contentType
    )
    
    # Create document record
    document_id = create_document(
        current_user["user_id"],
        s3_key,
        request.filename
    )
    
    return PresignResponse(
        uploadUrl=upload_url,
        key=s3_key,
        documentId=document_id
    )