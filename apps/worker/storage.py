import os
import boto3
# from typing import str
from dotenv import load_dotenv

load_dotenv()

s3_client = boto3.client(
    's3',
    region_name=os.getenv("AWS_REGION"),
    aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID"),
    aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY")
)


def download_s3_object(bucket: str, key: str, local_path: str) -> None:
    """Download S3 object to local file"""
    s3_client.download_file(bucket, key, local_path)


def get_content_type_from_key(key: str) -> str:
    """Determine content type from file extension"""
    if key.lower().endswith('.pdf'):
        return 'application/pdf'
    elif key.lower().endswith('.csv'):
        return 'text/csv'
    return 'application/octet-stream'