from pydantic_settings import BaseSettings
from typing import List


class Settings(BaseSettings):
    # AWS
    aws_region: str
    aws_access_key_id: str
    aws_secret_access_key: str
    s3_bucket_name: str
    s3_upload_prefix: str = "uploads/"
    sqs_queue_url: str

    # Cognito
    cognito_user_pool_id: str
    cognito_client_id: str
    cognito_jwks_url: str
    cognito_issuer: str
    cognito_audience: str

    # Backend
    backend_port: int = 8000
    backend_cors_origins: str = "http://localhost:3000"

    # Supabase
    supabase_url: str
    supabase_service_role_key: str
    supabase_anon_key: str

    # Security
    jwt_algorithms: str = "RS256"
    max_upload_bytes: int = 10485760

    # Misc
    app_env: str = "dev"

    class Config:
        env_file = ".env"

    @property
    def cors_origins(self) -> List[str]:
        return [origin.strip() for origin in self.backend_cors_origins.split(",")]


settings = Settings()