import boto3
from uuid import uuid4
from urllib.parse import quote
from core.config import settings


def create_presigned_upload_url(user_id: str, filename: str, content_type: str) -> tuple[str, str]:
    s3_client = boto3.client(
        's3',
        region_name=settings.aws_region,
        aws_access_key_id=settings.aws_access_key_id,
        aws_secret_access_key=settings.aws_secret_access_key
    )
    
    # Sanitize filename
    sanitized_filename = quote(filename.replace(" ", "_"))
    
    # Generate unique S3 key
    s3_key = f"{settings.s3_upload_prefix}{user_id}/{uuid4()}-{sanitized_filename}"
    
    # Generate presigned URL
    presigned_url = s3_client.generate_presigned_url(
        'put_object',
        Params={
            'Bucket': settings.s3_bucket_name,
            'Key': s3_key,
            'ContentType': content_type,
            'Metadata': {
                'max-size': str(settings.max_upload_bytes)
            }
        },
        ExpiresIn=3600  # 1 hour
    )
    
    return presigned_url, s3_key