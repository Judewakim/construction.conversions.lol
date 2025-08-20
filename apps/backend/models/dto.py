from pydantic import BaseModel
from typing import Optional, List, Any, Dict
from datetime import datetime


class PresignRequest(BaseModel):
    filename: str
    contentType: str


class PresignResponse(BaseModel):
    uploadUrl: str
    key: str
    documentId: str


class DocumentResponse(BaseModel):
    id: str
    user_id: str
    s3_key: str
    original_filename: str
    status: str
    created_at: datetime
    updated_at: Optional[datetime] = None
    extracted_json: Optional[Dict[str, Any]] = None
    error: Optional[str] = None


class DocumentUpdateRequest(BaseModel):
    vendor: Optional[str] = None
    date: Optional[str] = None
    total: Optional[float] = None
    lineItems: Optional[List[Dict[str, Any]]] = None
    status: Optional[str] = None


class HealthResponse(BaseModel):
    status: str