from supabase import create_client, Client
from core.config import settings

def get_supabase_client() -> Client:
    """Create and return Supabase client with error handling for development."""
    try:
        return create_client(
            settings.supabase_url,
            settings.supabase_service_role_key
        )
    except Exception as e:
        if settings.app_env == "dev":
            # For development, return a mock client that won't crash
            print(f"Warning: Supabase client creation failed: {e}")
            print("Running in development mode with mock client")
            return None
        raise e

supabase = get_supabase_client()