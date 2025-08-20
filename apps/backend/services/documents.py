from typing import Dict, Optional, Any
from uuid import uuid4
from .supabase_client import supabase


def create_document(user_id: str, s3_key: str, original_filename: str) -> str:
    if supabase is None:
        # Mock response for development
        return str(uuid4())
    
    document_id = str(uuid4())
    
    result = supabase.table("documents").insert({
        "id": document_id,
        "user_id": user_id,
        "s3_key": s3_key,
        "original_filename": original_filename,
        "status": "upload_url_issued"
    }).execute()
    
    return document_id


def get_document(document_id: str, user_id: str) -> Optional[Dict[str, Any]]:
    if supabase is None:
        # Mock response for development
        return {
            "id": document_id,
            "user_id": user_id,
            "s3_key": "mock/key",
            "original_filename": "mock.pdf",
            "status": "upload_url_issued"
        }
    
    result = supabase.table("documents").select("*").eq("id", document_id).eq("user_id", user_id).execute()
    
    if result.data:
        return result.data[0]
    return None


def update_document(document_id: str, user_id: str, **fields) -> bool:
    if supabase is None:
        # Mock response for development
        return True
    
    result = supabase.table("documents").update(fields).eq("id", document_id).eq("user_id", user_id).execute()
    
    return len(result.data) > 0