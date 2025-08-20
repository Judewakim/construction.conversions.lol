import os
from supabase import create_client, Client
from typing import Optional, Dict, Any
from dotenv import load_dotenv

load_dotenv()

supabase: Client = create_client(
    os.getenv("SUPABASE_URL"),
    os.getenv("SUPABASE_SERVICE_ROLE_KEY")
)


def get_document_by_s3_key(s3_key: str) -> Optional[Dict[str, Any]]:
    """Find document by S3 key"""
    result = supabase.table("documents").select("*").eq("s3_key", s3_key).execute()
    return result.data[0] if result.data else None


def update_document_status(document_id: str, status: str, **fields) -> bool:
    """Update document status and optional fields"""
    update_data = {"status": status, **fields}
    result = supabase.table("documents").update(update_data).eq("id", document_id).execute()
    return len(result.data) > 0